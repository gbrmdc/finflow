
from sqlalchemy import text

from utils.connections import (
    get_postgres_engine,
    get_snowflake_connection
)


def main():

    engine = get_postgres_engine()

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT current_database()")
            ).scalar()

            print(f"PostgreSQL: {result}")

    finally:
        engine.dispose()

    with get_snowflake_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    CURRENT_DATABASE(),
                    CURRENT_SCHEMA(),
                    CURRENT_WAREHOUSE(),
                    CURRENT_ROLE()
            """)

            result = cursor.fetchone()

            print(f"Snowflake: {result}")

    print("All connections successful.")


if __name__ == "__main__":
    main()
