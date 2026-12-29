import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    ToolMessage
)

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition
)

from llm import llm
from agent_tools import create_tools
from schema_tools import get_database_schema


def build_agent_graph(password, max_sql_attempts=3):

    # Create agent tools
    tools = create_tools(password)

    # Bind tools to the LLM
    model_with_tools = llm.bind_tools(tools)

    # Retrieve the authorized database schema
    schema = get_database_schema(password)

    # Define database context and business rules
    domain_context = f"""
Authorized database schema:

{json.dumps(schema, indent=2)}

Business rules:

- Use only retail.sales_enriched.
- Use only columns present in the database schema.
- The sales column is weekly_sales.
- Calculate total sales using SUM(weekly_sales).
- Perform aggregations in PostgreSQL.
- Preserve column aliases requested by the user.
- Do not invent database columns.
- Do not retrieve individual rows to calculate database-wide totals.
- If a SQL tool returns retryable=true, review the error and authorized schema, correct the query, and retry.
- Do not repeat the same failed SQL query.
- If retryable=false, stop retrying and explain the failure.
- Never invent results when SQL execution fails.
"""

    # Define the AI agent node
    def agent_node(state: MessagesState):

        messages = state["messages"]

        # Inject database context into the system message
        if messages and isinstance(messages[0], SystemMessage):

            model_messages = [
                SystemMessage(
                    content=messages[0].content + "\n" + domain_context
                ),
                *messages[1:]
            ]

        else:

            model_messages = [
                SystemMessage(content=domain_context),
                *messages
            ]

        # Invoke the LLM
        response = model_with_tools.invoke(model_messages)

        # Update graph state
        return {"messages": [response]}


    # Initialize the LangGraph workflow
    def route_agent(state: MessagesState):

        messages = state["messages"]

        latest_message = messages[-1]

        if not latest_message.tool_calls:

            return END

        sql_attempts = 0

        for message in reversed(messages):

            if isinstance(message, HumanMessage):

                break

            if isinstance(message, AIMessage):

                for call in message.tool_calls:

                    if call["name"] == "run_sql":

                        sql_attempts += 1

        requests_sql = any(
            call["name"] == "run_sql"
            for call in latest_message.tool_calls
        )

        if requests_sql and sql_attempts > max_sql_attempts:

            return "sql_limit"

        return "tools"

    def sql_limit_node(state: MessagesState):

        latest_message = state["messages"][-1]

        tool_responses = []

        for call in latest_message.tool_calls:

            tool_responses.append(
                ToolMessage(
                    content=json.dumps({
                        "status": "error",
                        "error_type": "SQLAttemptLimitExceeded",
                        "retryable": False
                    }),
                    tool_call_id=call["id"],
                    name=call["name"]
                )
            )

        final_message = AIMessage(
            content="The SQL execution limit has been reached. "
                    "Unable to complete the requested analysis."
        )

        return {
            "messages": [
                *tool_responses,
                final_message
            ]
        }
    workflow = StateGraph(MessagesState)

    # Register nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("sql_limit", sql_limit_node)

    workflow.add_node(
        "tools",
        ToolNode(tools)
    )

    # Define the starting point
    workflow.add_edge(START, "agent")

    # Define conditional routing
    workflow.add_conditional_edges(
        "agent",
        route_agent,
        {
            "tools": "tools",
            "sql_limit": "sql_limit",
            END: END
        }
    )

    # Return tool results to the agent
    workflow.add_edge("tools", "agent")
    workflow.add_edge("sql_limit", END)

    # Compile the workflow
    graph = workflow.compile()

    return graph