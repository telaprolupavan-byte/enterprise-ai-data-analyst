import json
import psycopg

from sqlglot.errors import SqlglotError
from decimal import Decimal

from langchain_core.tools import tool

from schema_tools import get_database_schema
from sql_tools import execute_sql


def create_tools(password):

    last_results = None

    @tool
    def get_schema() -> str:
        """Retrieve the Walmart database schema."""

        schema = get_database_schema(password)

        return json.dumps(schema)



    @tool
    def run_sql(sql: str) -> str:
        """Execute a validated PostgreSQL SELECT query
        against retail.sales_enriched."""

        nonlocal last_results

        last_results = None

        print("\n[SQL TOOL] Generated query:")
        print(sql)

        try:

            last_results = execute_sql(sql, password)

            if last_results:
                print(
                    "[SQL TOOL] Returned columns:",
                    list(last_results[0].keys())
                )

            return json.dumps(
                last_results,
                default=str
            )

        except psycopg.Error as error:

            retryable = error.sqlstate in {
                "42703",
                "42P01",
                "42601",
                "42803"
            }

            return json.dumps({
                "status": "error",
                "error_type": type(error).__name__,
                "message": (
                    error.diag.message_primary
                    if retryable
                    else "Database execution failed."
                ),
                "retryable": retryable
            })

        except (ValueError, SqlglotError):

            return json.dumps({
                "status": "error",
                "error_type": "SQLValidationError",
                "message": "Generate an authorized SELECT query.",
                "retryable": True
            })
      


    @tool
    def sum_result_column(column_name: str) -> str:
        """Calculate the exact sum of a numeric column
        from the most recent SQL query results."""

        if not last_results:
            return "Error: No database results available."

        values = [
            row[column_name]
            for row in last_results
        ]

        total = sum(
            (Decimal(str(value)) for value in values),
            Decimal("0")
        )

        return str(total)


    return [
        get_schema,
        run_sql,
        sum_result_column
    ]