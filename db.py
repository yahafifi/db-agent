import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_connection():

    connection = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

    return connection



def run_sql(query):

    connection = get_connection()

    try:

        # Make the transaction read-only
        connection.set_session(
            readonly=True,
            autocommit=False
        )

        cursor = connection.cursor()

        # Avoid queries running forever
        cursor.execute(
            "SET LOCAL statement_timeout = '10s';"
        )

        cursor.execute(query)

        rows = cursor.fetchall()

        columns = [
            description[0]
            for description in cursor.description
        ]

        cursor.close()

        connection.commit()

        return {
            "columns": columns,
            "rows": rows
        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def get_database_schema():

    connection = get_connection()

    cursor = connection.cursor()

    query = """
    SELECT
        table_name,
        column_name,
        data_type
    FROM information_schema.columns
    WHERE table_schema = 'public'
    ORDER BY table_name, ordinal_position;
    """

    cursor.execute(query)

    rows = cursor.fetchall()

    cursor.close()
    connection.close()

    tables = {}

    for table_name, column_name, data_type in rows:

        if table_name not in tables:
            tables[table_name] = []

        tables[table_name].append(
            f"{column_name} {data_type}"
        )

    schema_lines = []

    for table_name, columns in tables.items():

        columns_text = ", ".join(columns)

        schema_lines.append(
            f"{table_name}({columns_text})"
        )

    return "\n".join(schema_lines)

