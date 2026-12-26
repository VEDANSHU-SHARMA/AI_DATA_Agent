import psycopg2
from psycopg2 import sql


class DatabaseUtil:

    def __init__(self, db_config):
        self.db_config = db_config
        self.connection = psycopg2.connect(**db_config)   # fail loudly if the DB is unreachable

    def schema_details(self, schema_name):
        connection = self.connection
        cursor = connection.cursor()
        schema_info_context = f"Database Schema: {schema_name}\n"

        try:
            cursor.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = %s;",
                (schema_name,),
            )
            for (table_name,) in cursor.fetchall():
                schema_info_context += f"\nTable: {table_name}\n"

                # ORDER BY ordinal_position keeps columns in the same order as the sample rows
                cursor.execute(
                    "SELECT column_name, data_type FROM information_schema.columns "
                    "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position;",
                    (schema_name, table_name),
                )
                columns = cursor.fetchall()
                col_names = [c[0] for c in columns]
                for column_name, data_type in columns:
                    schema_info_context += f"  Column: {column_name}, Data Type: {data_type}\n"

                # Select columns explicitly so sample rows always match the listed order
                cursor.execute(f"SELECT {', '.join(col_names)} FROM {schema_name}.{table_name} LIMIT 5;")
                schema_info_context += "  Sample Data:\n"
                for row in cursor.fetchall():
                    # Cut long text so the prompt stays small (the stored data is unchanged)
                    short_row = tuple(v[:80] if isinstance(v, str) else v for v in row)
                    schema_info_context += f"    {short_row}\n"

        except Exception as e:
            print(f"Error fetching schema details: {e}")
            schema_info_context = f"Error fetching schema details: {e}"
        finally:
            cursor.close()
            connection.close()

        return schema_info_context

    def execute_sql(self, query):
        connection = self.connection
        connection.set_session(readonly=True)   # Postgres itself will refuse any write
        cursor = connection.cursor()
        try:
            cursor.execute(query)
            result = cursor.fetchall()
            connection.commit()
            return str(result)
        except Exception as e:
            print(f"Error executing query: {e}")
            connection.rollback()
            return None
        finally:
            cursor.close()
            connection.close()

    def schema_summary(self, schema_name):
        """Tables, row counts and columns as plain data (used by the UI's data panel)."""
        cursor = self.connection.cursor()
        try:
            cursor.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = %s AND table_type = 'BASE TABLE' ORDER BY table_name;",
                (schema_name,),
            )
            summary = []
            for (table_name,) in cursor.fetchall():
                cursor.execute(
                    "SELECT column_name, data_type FROM information_schema.columns "
                    "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position;",
                    (schema_name, table_name),
                )
                columns = [{"name": c, "type": t} for c, t in cursor.fetchall()]
                cursor.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                        sql.Identifier(schema_name), sql.Identifier(table_name)
                    )
                )
                summary.append({"table": table_name, "rows": cursor.fetchone()[0], "columns": columns})
            return summary
        finally:
            cursor.close()
            self.connection.close()