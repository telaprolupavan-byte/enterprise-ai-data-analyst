import psycopg

from db_config import (
    DB_NAME,
    DB_USER,
    DB_SCHEMA,
    ALLOWED_TABLE
)


def get_database_schema(password=None):

    with psycopg.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=password
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = %s
                AND table_name = %s
                ORDER BY ordinal_position
            """, (DB_SCHEMA, ALLOWED_TABLE))

            results = cursor.fetchall()

    schema = {
        f"{DB_SCHEMA}.{ALLOWED_TABLE}": [
            f"{column} {datatype}"
            for column, datatype in results
        ]
    }

    return schema


def build_sql_prompt(question, password=None):

    schema = get_database_schema(password)

    prompt = f"""
You are an expert Walmart retail data analyst.

Database schema:
{schema}

Business rules:
- Use only retail.sales_enriched.
- Each record represents a store, department and week.
- Use weekly_sales to calculate total sales.
- Use store_id to identify stores.
- Use dept_id to identify departments.
- Use week_date for time-based analysis.
- Use is_holiday for holiday analysis.
- Do not invent customer, product or profit information.
- Use PostgreSQL syntax.
- Generate only one SELECT query.
- Return SQL without explanations.

User question:
{question}
"""

    return prompt