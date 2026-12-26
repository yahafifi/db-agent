import re
from psycopg2 import Error as PostgreSQLError
from db import get_database_schema, run_sql
# from local_llm import ask_ollama
from cloud_llm import ask_groq

def clean_sql(text):

    text = text.strip()

    # Remove markdown code blocks
    text = text.replace("```sql", "")
    text = text.replace("```SQL", "")
    text = text.replace("```", "")

    # Find the first SELECT statement
    match = re.search(
        r"(SELECT\s+.*?;)",
        text,
        re.IGNORECASE | re.DOTALL
    )

    if match:
        return match.group(1).strip()

    # If there is no semicolon
    match = re.search(
        r"(SELECT\s+.*)",
        text,
        re.IGNORECASE | re.DOTALL
    )

    if match:
        return match.group(1).strip()

    return text.strip()


def generate_sql(question, schema):

    prompt = f"""
You are a PostgreSQL expert working ONLY with the DVDRental database.

DATABASE SCHEMA:

{schema}

IMPORTANT DVDRental TERMINOLOGY:

- employees means staff
- employee means staff
- movies means film
- movie means film
- clients means customer
- customers means customer
- rentals means rental
- payments means payment

RULES:

1. Return ONE PostgreSQL SELECT query only.
2. Do not write explanations.
3. Do not use markdown.
4. Do not invent tables or columns.
5. Use ONLY tables and columns found in the schema.
6. Read-only queries only.
7. Never use INSERT, UPDATE, DELETE, DROP, ALTER, CREATE or TRUNCATE.
8. Use LIMIT 100 when returning many rows.
9. If the user uses a general business word, map it to the closest DVDRental table.
10. Employees in DVDRental are stored in the staff table.

Example:

User:
get employees names

SQL:
SELECT first_name, last_name
FROM staff;

User question:
{question}

SQL:
"""

    result = ask_groq(prompt)

    sql = clean_sql(result)

    return sql

def validate_sql(sql):

    sql_lower = sql.lower().strip()

    forbidden_words = [
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "truncate",
        "create",
        "grant",
        "revoke"
    ]

    if not sql_lower.startswith("select"):
        return False

    for word in forbidden_words:

        pattern = rf"\b{word}\b"

        if re.search(pattern, sql_lower):
            return False

    # Prevent multiple SQL statements

    sql_without_last_semicolon = sql.rstrip().rstrip(";")

    if ";" in sql_without_last_semicolon:
        return False

    return True

def fix_sql(
    question,
    schema,
    previous_sql,
    database_error
):

    prompt = f"""
You are an expert PostgreSQL assistant.

A SQL query you generated produced an error.

DATABASE SCHEMA:

{schema}

USER QUESTION:

{question}

FAILED SQL:

{previous_sql}

POSTGRESQL ERROR:

{database_error}

Fix the SQL query.

RULES:

1. Return SQL only.
2. Do not explain anything.
3. Use SELECT only.
4. Never modify the database.
5. Use only tables and columns from the schema.

CORRECT SQL:
"""

    sql = ask_groq(prompt)

    return clean_sql(sql)


def generate_final_answer(
    question,
    sql,
    result
):

    prompt = f"""
You are a helpful data assistant.

The user asked:

{question}

The following PostgreSQL query was executed:

{sql}

The database returned:

Columns:
{result["columns"]}

Rows:
{result["rows"]}

Answer the user's original question clearly.

Do not discuss SQL unless necessary.

Keep the answer concise.
"""

    answer = ask_groq(prompt)

    return answer.strip()



def ask_database(question):

    print("\nReading database schema...")

    schema = get_database_schema()

    print("\nGenerating SQL...")

    sql = generate_sql(
        question,
        schema
    )

    print("\nGenerated SQL:")

    print(sql)

    if not validate_sql(sql):

        return {
            "sql": sql,
            "result": None,
            "answer": "The generated SQL query was blocked because it was not read-only.",
            "corrected": False
        }

    corrected = False

    try:

        print("\nRunning SQL...")

        result = run_sql(sql)

    except PostgreSQLError as error:

        print("\nSQL failed.")

        print(error)

        print("\nTrying to correct SQL...")

        corrected_sql = fix_sql(
            question,
            schema,
            sql,
            str(error)
        )

        print("\nCorrected SQL:")

        print(corrected_sql)

        if not validate_sql(corrected_sql):

            return {
                "sql": corrected_sql,
                "result": None,
                "answer": "The corrected SQL query was blocked because it was not read-only.",
                "corrected": True
            }

        sql = corrected_sql
        corrected = True

        result = run_sql(sql)

    print("\nGenerating final answer...")

    answer = generate_final_answer(
        question,
        sql,
        result
    )

    return {
        "sql": sql,
        "result": result,
        "answer": answer,
        "corrected": corrected
    }
