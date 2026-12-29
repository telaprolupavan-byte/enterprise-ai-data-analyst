import re
import psycopg
import sqlglot

from sqlglot import exp
from psycopg.rows import dict_row
from db_config import (
    DB_NAME,
    DB_USER,
    DB_SCHEMA,
    ALLOWED_TABLE
)


def validate_sql(query):

    query = query.strip()

    # Remove Markdown code fences
    match = re.fullmatch(
        r"```(?:sql|postgresql)?\s*(.*?)\s*```",
        query,
        re.DOTALL | re.IGNORECASE
    )

    if match:
        query = match.group(1)

    # Parse SQL
    statements = [
        statement
        for statement in sqlglot.parse(
            query, read="postgres"
        )
        if statement is not None
    ]

    # Allow only one SELECT statement
    if len(statements) != 1:
        raise ValueError("Only one SQL statement is allowed.")

    statement = statements[0]

    if not isinstance(statement, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    forbidden = {
        "Into", "Lock", "With", "Subquery",
        "Insert", "Update", "Delete", "Command"
    }

    for node in statement.walk():

        if type(node).__name__ in forbidden:
            raise ValueError("Unsupported SQL operation.")

    if len(list(statement.find_all(exp.Select))) != 1:
        raise ValueError("Nested queries are not supported.")

    # Verify allowed tables
    allowed_tables = {ALLOWED_TABLE}

    tables = list(statement.find_all(exp.Table))

    if not tables:
        raise ValueError("A database table is required.")

    for table in tables:

        if (
            not isinstance(table.this, exp.Identifier)
            or table.name not in allowed_tables
            or table.db != DB_SCHEMA
            or table.catalog
        ):
            raise ValueError("Unauthorized table access.")

    # Verify allowed functions
    allowed_functions = {
        "SUM", "COUNT", "AVG", "MIN", "MAX",
        "ROUND", "COALESCE", "NULLIF", "CAST",
        "AND", "OR", "EXTRACT", "CASE", "IF",
        "LOWER", "UPPER"
    }

    for node in statement.walk():

        if isinstance(node, exp.Dot):
            raise ValueError("Qualified functions are not allowed.")

        if isinstance(node, exp.Func):

            name = (
                node.name.upper()
                if isinstance(node, exp.Anonymous)
                else node.sql_name().upper()
            )

            if name not in allowed_functions:
                raise ValueError(f"Unsupported function: {name}")

    return statement.sql(
        dialect="postgres",
        comments=False
    )


def execute_sql(query, password):

    safe_query = validate_sql(query)

    with psycopg.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=password,
        row_factory=dict_row
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute("SET TRANSACTION READ ONLY")

            cursor.execute(
                "SET LOCAL statement_timeout = '5s'"
            )

            cursor.execute(
                f"SELECT * FROM ({safe_query}) AS result LIMIT 100"
            )

            results = cursor.fetchall()

    return results