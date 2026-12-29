import json

from decimal import Decimal
from getpass import getpass
from unittest.mock import patch
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

from agent_tools import create_tools
from graph_workflow import build_agent_graph


password = getpass("Walmart database password: ")

tools = create_tools(password)

tool_map = {t.name: t for t in tools}


# Step 1: Deliberately execute incorrect SQL

bad_sql = """
SELECT SUM(sales_amount)
FROM retail.sales_enriched;
"""

error_result = tool_map["run_sql"].invoke({
    "sql": bad_sql
})

error_data = json.loads(error_result)

assert error_data["status"] == "error"
assert error_data["retryable"] is True

print("Error handling: PASS")


# Step 2: Construct the failed conversation

question = HumanMessage(
    content="What is total historical sales revenue? Name the result total_sales."
)

failed_call = AIMessage(
    content="",
    tool_calls=[
        {
            "name": "run_sql",
            "args": {"sql": bad_sql},
            "id": "call_recovery_test"
        }
    ]
)

error_message = ToolMessage(
    content=error_result,
    tool_call_id="call_recovery_test",
    name="run_sql"
)


# Step 3: Execute automatic recovery

graph = build_agent_graph(password)

response = graph.invoke(
    {
        "messages": [
            question,
            failed_call,
            error_message
        ]
    },
    config={
        "recursion_limit": 12,
        "max_concurrency": 1
    }
)


# Step 4: Extract successful SQL results

actual = None
sql_call_ids = set()

for message in response["messages"]:

    if isinstance(message, AIMessage):

        for call in message.tool_calls:

            if call["name"] == "run_sql":

                sql_call_ids.add(call["id"])

    elif isinstance(message, ToolMessage):

        if (
            message.tool_call_id in sql_call_ids
            and message.tool_call_id != "call_recovery_test"
        ):

            data = json.loads(message.content)

            if isinstance(data, list):

                actual = data


# Step 5: Verify against known ground truth

expected = Decimal("6737218987.11")

assert actual is not None
assert len(actual) == 1

actual_total = Decimal(str(actual[0]["total_sales"]))

assert actual_total == expected

print("Automatic SQL recovery: PASS")
print("Result accuracy: PASS")

print("\nFinal AI Answer:")
print(response["messages"][-1].content)
print("\n===== SQL RETRY LIMIT TEST =====")

limited_graph = build_agent_graph(
    password,
    max_sql_attempts=1
)

with patch("agent_tools.execute_sql") as sql_executor:

    limited_response = limited_graph.invoke(
        {
            "messages": [
                question,
                failed_call,
                error_message
            ]
        },
        config={
            "recursion_limit": 12,
            "max_concurrency": 1
        }
    )

    sql_executor.assert_not_called()

limit_errors = [
    json.loads(message.content)
    for message in limited_response["messages"][3:]
    if isinstance(message, ToolMessage)
    and message.name == "run_sql"
]

assert any(
    isinstance(error, dict)
    and error.get("error_type") == "SQLAttemptLimitExceeded"
    for error in limit_errors
)

print("SQL retry limit: PASS")
print("Additional SQL execution prevented: PASS")

print("\nFinal Response:")
print(limited_response["messages"][-1].content)