import json
import time

from pathlib import Path
from getpass import getpass
from decimal import Decimal, InvalidOperation

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from graph_workflow import build_agent_graph
from sql_tools import execute_sql

BASE_DIR = Path(__file__).parent


def normalize(value):
    if value is None or isinstance(value, bool):
        return str(value)

    try:
        return str(Decimal(str(value)).normalize())
    except InvalidOperation:
        return str(value)


def normalize_rows(rows, columns, ordered):
    normalized = [
        tuple(normalize(row[column]) for column in columns)
        for row in rows
    ]

    if not ordered:
        normalized.sort()

    return normalized


def extract_sql_results(messages):
    tool_names = {}
    latest_rows = None
    attempts = 0
    successes = 0

    for message in messages:

        for call in getattr(message, "tool_calls", []):
            tool_names[call["id"]] = call["name"]

        if not isinstance(message, ToolMessage):
            continue

        name = tool_names.get(
            message.tool_call_id,
            message.name
        )

        if name != "run_sql":
            continue

        attempts += 1

        if getattr(message, "status", None) == "error":
            continue

        try:
            rows = json.loads(message.content)

            if isinstance(rows, list) and all(
                isinstance(row, dict) for row in rows
            ):
                latest_rows = rows
                successes += 1

        except (ValueError, TypeError):
            continue

    return latest_rows, attempts, successes


password = getpass("Walmart database password: ")

with open(BASE_DIR / "test_cases.json") as file:
    test_cases = json.load(file)

evaluations = []
total_attempts = 0
total_successes = 0

for case in test_cases:

    print(f"\nRunning {case['id']}")

    expected = execute_sql(
        case["reference_sql"],
        password
    )

    actual = None
    start_time = time.perf_counter()

    try:
        graph = build_agent_graph(password)

        result = graph.invoke(
            {
                "messages": [
                    SystemMessage(content="""
You are an enterprise AI data analyst.

Use the schema tool to understand the database.
Use the SQL tool to retrieve business data.
Use the calculator tool for exact calculations.
Do not invent information.
Call dependent tools one at a time.
"""),
                    HumanMessage(content=case["question"])
                ]
            },
            config={
                "recursion_limit": 12,
                "max_concurrency": 1
            }
        )

        actual, attempts, successes = extract_sql_results(
            result["messages"]
        )

        total_attempts += attempts
        total_successes += successes

        passed = (
            actual is not None
            and normalize_rows(
                actual,
                case["columns"],
                case["ordered"]
            )
            == normalize_rows(
                expected,
                case["columns"],
                case["ordered"]
            )
        )

        answer = result["messages"][-1].content

    except Exception as error:
        passed = False

        print("Error Type:", type(error).__name__)
        print("Error Details:", str(error))

        answer = f"{type(error).__name__}: {error}"

    latency = time.perf_counter() - start_time

    evaluations.append({
        "test_id": case["id"],
        "question": case["question"],
        "passed": passed,
        "latency_seconds": round(latency, 2),
        "expected": expected,
        "actual": actual,
        "final_answer": answer
    })

    print("Result:", "PASS" if passed else "FAIL")
    print("Latency:", round(latency, 2), "seconds")

    if not passed:
        print("Expected:", expected)
        print("Actual:", actual)


passed_count = sum(
    item["passed"] for item in evaluations
)

total_tests = len(evaluations)

accuracy = passed_count / total_tests * 100

tool_success_rate = (
    total_successes / total_attempts * 100
    if total_attempts else 0
)

average_latency = sum(
    item["latency_seconds"] for item in evaluations
) / total_tests

report = {
    "total_tests": total_tests,
    "passed_tests": passed_count,
    "failed_tests": total_tests - passed_count,
    "sql_result_accuracy": round(accuracy, 2),
    "sql_tool_success_rate": round(tool_success_rate, 2),
    "average_latency_seconds": round(average_latency, 2),
    "test_results": evaluations
}

with open(BASE_DIR / "results.json", "w") as file:
    json.dump(report, file, indent=4, default=str)

print("\n===== AI EVALUATION REPORT =====")
print("Total Tests:", total_tests)
print("Passed:", passed_count)
print("Failed:", total_tests - passed_count)
print("SQL Result Accuracy:", accuracy, "%")
print("SQL Tool Success Rate:", tool_success_rate, "%")
print("Average Latency:", round(average_latency, 2))
print("\nReport saved to evaluation/results.json")
