# Database logic used by the UI: add, list, read and delete tables

import io
import os
import re

import pandas as pd
import psycopg2
from psycopg2 import sql

from utils.database import DatabaseUtil


# Connection settings from .env
def db_config():
    return {
        "host": os.environ["host"],
        "port": os.environ["port"],
        "user": os.environ["user"],
        "password": os.environ["password"],
        "dbname": os.environ["database"],
    }


# Tables with row counts and columns
def list_tables():
    return DatabaseUtil(db_config()).schema_summary("public")


# Lowercase letters, digits and "_" only, so the SQL agent can use names without quotes
def clean_name(text):
    name = re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "column"
    return f"c_{name}" if name[0].isdigit() else name


# Match the pandas column type to a PostgreSQL type
def pg_type(series):
    if pd.api.types.is_bool_dtype(series):
        return "BOOLEAN"
    if pd.api.types.is_integer_dtype(series):
        return "BIGINT"
    if pd.api.types.is_float_dtype(series):
        return "DOUBLE PRECISION"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "TIMESTAMP"
    return "TEXT"


# Creates "upload_<file name>" and inserts all rows. It never replaces an existing table.
def add_to_database(df, file_name):
    table = f"upload_{clean_name(os.path.splitext(file_name)[0])}"[:60]

    connection = psycopg2.connect(**db_config())
    try:
        # "with connection" commits on success and rolls back on any error
        with connection, connection.cursor() as cursor:
            # Words like "order" or "user" cannot be plain column names
            cursor.execute("SELECT word FROM pg_get_keywords() WHERE catcode IN ('R', 'T')")
            reserved = {row[0] for row in cursor.fetchall()}

            columns = []
            for original in df.columns:
                name = clean_name(original)[:55]
                if name in reserved:
                    name = f"{name}_col"
                base, number = name, 2
                while name in columns:
                    name, number = f"{base}_{number}", number + 1
                columns.append(name)

            definitions = sql.SQL(", ").join(
                sql.SQL("{} {}").format(sql.Identifier(name), sql.SQL(pg_type(df.iloc[:, i])))
                for i, name in enumerate(columns)
            )
            cursor.execute(sql.SQL("CREATE TABLE {} ({})").format(sql.Identifier(table), definitions))

            # Send all rows at once; missing values become NULL
            buffer = io.StringIO()
            df.to_csv(buffer, index=False, header=False)
            buffer.seek(0)
            cursor.copy_expert(
                sql.SQL("COPY {} FROM STDIN WITH (FORMAT csv)").format(sql.Identifier(table)).as_string(connection),
                buffer,
            )
    finally:
        connection.close()

    return table


# First 100 rows of a table, using a read-only session
def read_table(table):
    connection = psycopg2.connect(**db_config())
    try:
        connection.set_session(readonly=True)
        with connection.cursor() as cursor:
            cursor.execute(sql.SQL("SELECT * FROM public.{} LIMIT 100").format(sql.Identifier(table)))
            columns = [column[0] for column in cursor.description]
            return pd.DataFrame(cursor.fetchall(), columns=columns)
    finally:
        connection.close()


# Deletes a table, only if it was created by an upload
def delete_table(table):
    if not table.startswith("upload_"):
        raise ValueError("Only uploaded tables can be deleted")

    connection = psycopg2.connect(**db_config())
    try:
        with connection, connection.cursor() as cursor:
            cursor.execute(sql.SQL("DROP TABLE public.{}").format(sql.Identifier(table)))
    finally:
        connection.close()
