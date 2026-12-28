import psycopg

with psycopg.connect(
    dbname="enterprise_analytics"
) as connection:

    with connection.cursor() as cursor:

        cursor.execute("SELECT * FROM orders")

        results = cursor.fetchall()

        for row in results:
            print(row)