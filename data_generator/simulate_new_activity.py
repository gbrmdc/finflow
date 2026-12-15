
import logging

from uuid import uuid4

import numpy as np

from sqlalchemy import text

from utils.connections import get_postgres_engine


N_NEW_TRANSACTIONS = 100

N_UPDATED_TRANSACTIONS = 20

SEED = 42

rng = np.random.default_rng(SEED)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def insert_transactions(connection):

    rows = []

    for _ in range(N_NEW_TRANSACTIONS):

        rows.append({

            "transaction_id": (
                f"TX-{uuid4().hex.upper()}"
            ),

            "customer_id": int(
                rng.integers(1, 2001)
            ),

            "merchant_id": int(
                rng.integers(1, 101)
            ),

            "amount": round(
                float(rng.uniform(5, 500)),
                2
            ),

            "currency": str(
                rng.choice(["EUR", "USD", "GBP"])
            ),

            "status": "pending",

            "payment_method": str(

                rng.choice([

                    "credit_card",

                    "debit_card",

                    "bank_transfer"

                ])

            )

        })

    connection.execute(

        text("""

            INSERT INTO public.transactions (

                transaction_id,

                customer_id,

                merchant_id,

                amount,

                currency,

                status,

                payment_method,

                created_at

            )

            VALUES (

                :transaction_id,

                :customer_id,

                :merchant_id,

                :amount,

                :currency,

                :status,

                :payment_method,

                CURRENT_TIMESTAMP

            )

        """),

        rows

    )

    logger.info(
        "Inserted %s new transactions",
        len(rows)
    )


def update_transactions(connection):

    result = connection.execute(

        text("""

            UPDATE public.transactions

            SET status = 'declined'

            WHERE source_row_id IN (

                SELECT t.source_row_id

                FROM public.transactions t

                WHERE t.status = 'pending'

                AND t.created_at < CURRENT_TIMESTAMP
                    - INTERVAL '1 day'

                AND (

                    SELECT COUNT(*)

                    FROM public.transactions d

                    WHERE d.transaction_id
                        = t.transaction_id

                ) = 1

                ORDER BY t.source_row_id

                LIMIT :limit

            )

        """),

        {"limit": N_UPDATED_TRANSACTIONS}

    )

    logger.info(
        "Updated %s existing transactions",
        result.rowcount
    )


def main():

    engine = get_postgres_engine()

    try:

        with engine.begin() as connection:

            update_transactions(connection)

            insert_transactions(connection)

        logger.info(
            "Source activity simulation completed."
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    main()
