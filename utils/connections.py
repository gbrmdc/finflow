
import os
from pathlib import Path

import snowflake.connector

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from cryptography.hazmat.primitives import serialization


ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")


def get_postgres_engine():

    database_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=int(os.environ["POSTGRES_PORT"]),
        database=os.environ["POSTGRES_DB"]
    )

    return create_engine(
        database_url,
        pool_pre_ping=True
    )


def get_snowflake_connection():

    key_path = (
        ROOT_DIR
        / os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"]
    )

    passphrase = os.environ[
        "SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"
    ]

    private_key = serialization.load_pem_private_key(
        key_path.read_bytes(),
        password=passphrase.encode()
    )

    private_key_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema=os.environ["SNOWFLAKE_SCHEMA"],
        authenticator="SNOWFLAKE_JWT",
        private_key=private_key_der,
        timezone="UTC",
        enable_server_session_keep_alive_auto_detection=True
    )
