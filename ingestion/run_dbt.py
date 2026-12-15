import argparse
import logging
import os
import subprocess
import sys

from pathlib import Path
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[1]

DBT_PROJECT_DIR = ROOT_DIR / "dbt_project"

DBT_EXECUTABLE = Path(sys.executable).parent / "dbt"


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def run_dbt(command):

    load_dotenv(
        ROOT_DIR / ".env",
        override=True
    )

    env = os.environ.copy()

    key_path = Path(
        env["DBT_SNOWFLAKE_PRIVATE_KEY_PATH"]
    )

    if not key_path.is_absolute():

        key_path = ROOT_DIR / key_path

    env["DBT_SNOWFLAKE_PRIVATE_KEY_PATH"] = str(
        key_path.resolve()
    )

    if not DBT_EXECUTABLE.is_file():

        raise FileNotFoundError(
            f"dbt executable not found: {DBT_EXECUTABLE}"
        )

    dbt_commands = {

        "build": [
            "build"
        ],

        "validate": [
            "run-operation",
            "validate_pipeline"
        ],

        "debug": [
            "debug"
        ]

    }

    args = [

        str(DBT_EXECUTABLE),

        *dbt_commands[command],

        "--project-dir",
        str(DBT_PROJECT_DIR),

        "--profiles-dir",
        str(DBT_PROJECT_DIR)

    ]

    logger.info(
        "Executing dbt command: %s",
        command
    )

    subprocess.run(

        args,

        cwd=ROOT_DIR,

        env=env,

        check=True

    )

    logger.info(
        "dbt command completed successfully."
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "command",

        choices=[
            "build",
            "validate",
            "debug"
        ]

    )

    args = parser.parse_args()

    run_dbt(args.command)


if __name__ == "__main__":

    main()
