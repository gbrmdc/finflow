
import os
from pathlib import Path

import pandas as pd

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.types import Numeric, DateTime, Date

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"

load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.environ["POSTGRES_HOST"],
    port=int(os.environ["POSTGRES_PORT"]),
    database=os.environ["POSTGRES_DB"]
)

engine = create_engine(DATABASE_URL)

TABLES = {
    "customers": {
        "created_at": Date()
    },

    "merchants": {
        "fee_rate": Numeric(8, 4)
    },

    "transactions": {
        "amount": Numeric(18, 2),
        "created_at": DateTime(timezone=True)
    },

    "settlements": {
        "fee_amount": Numeric(18, 2),
        "settlement_amount": Numeric(18, 2),
        "settled_at": DateTime(timezone=True)
    },

    "chargebacks": {
        "amount": Numeric(18, 2),
        "chargeback_at": DateTime(timezone=True)
    }
}

def load_table(connection, table_name, column_types):

    file_path = DATA_DIR / f"{table_name}.csv"

    print(f"Loading {table_name}...")

    df = pd.read_csv(file_path)

    for column, sql_type in column_types.items():

        if isinstance(sql_type, DateTime):
            df[column] = pd.to_datetime(
                df[column],
                utc=True
            )

        elif isinstance(sql_type, Date):
            df[column] = pd.to_datetime(
                df[column]
            ).dt.date

    df.to_sql(
        name=table_name,
        con=connection,
        schema="public",
        if_exists="replace",
        index=False,
        chunksize=5000,
        dtype=column_types
    )

    print(f"{table_name}: {len(df):,} records loaded")

def main():

    print("Connecting to PostgreSQL...")

    try:
        with engine.begin() as connection:

            connection.execute(text("SELECT 1"))

            print("Connection successful.\n")

            for table_name, column_types in TABLES.items():

                load_table(
                    connection,
                    table_name,
                    column_types
                )

        print("\nAll tables loaded successfully.")

    finally:
        engine.dispose()

if __name__ == "__main__":
    main()
