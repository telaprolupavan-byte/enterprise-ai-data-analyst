import psycopg




def get_database_schema():

    with psycopg.connect(
        dbname="enterprise_analytics"
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    table_name,
                    column_name,
                    data_type
                FROM information_schema.columns
                WHERE table_schema = 'public'
                ORDER BY table_name, ordinal_position;
            """)

            results = cursor.fetchall()

    schema = {}

    for table, column, datatype in results:

        if table not in schema:
            schema[table] = []

        schema[table].append(
            f"{column} {datatype}"
        )


    return schema

def build_sql_prompt(question):

    schema = get_database_schema()

    prompt = f"""
You are an expert PostgreSQL analyst.

Database schema:
{schema}

Database relationship:
orders.customer_id = customers.customer_id

Business rules:
- Revenue includes completed orders only.
- Use PostgreSQL syntax.
- Generate only a SELECT query.
- Do not invent tables or columns.
- Return only SQL without explanations.

User question:
{question}
"""

    return prompt


if __name__ == "__main__":
    question = input("Enter your business question: ")

    prompt = build_sql_prompt(question)

    print(prompt)