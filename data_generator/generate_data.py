
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42

rng = np.random.default_rng(SEED)

fake = Faker()
Faker.seed(SEED)

N_CUSTOMERS = 2_000
N_MERCHANTS = 100
N_TRANSACTIONS = 50_000

START_DATE = pd.Timestamp("2026-01-01")
END_DATE = pd.Timestamp("2026-07-01")

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

def generate_customers():

    customers = pd.DataFrame({
        "customer_id": range(1, N_CUSTOMERS + 1),

        "customer_name": [
            fake.name()
            for _ in range(N_CUSTOMERS)
        ],

        "country": rng.choice(
            ["PT", "ES", "FR", "DE", "GB"],
            size=N_CUSTOMERS,
            p=[0.35, 0.20, 0.20, 0.15, 0.10]
        ),

        "created_at": [
            fake.date_between(
                start_date=pd.Timestamp("2023-01-01").date(),
                end_date=pd.Timestamp("2025-12-31").date()
            )
            for _ in range(N_CUSTOMERS)
        ]
    })

    return customers

def generate_merchants():

    merchants = pd.DataFrame({
        "merchant_id": range(1, N_MERCHANTS + 1),

        "merchant_name": [
            fake.company()
            for _ in range(N_MERCHANTS)
        ],

        "category": rng.choice(
            [
                "electronics",
                "fashion",
                "food",
                "travel",
                "services"
            ],
            size=N_MERCHANTS
        ),

        "country": rng.choice(
            ["PT", "ES", "FR", "DE", "GB"],
            size=N_MERCHANTS
        ),

        "fee_rate": rng.uniform(
            0.01,
            0.03,
            N_MERCHANTS
        ).round(4)
    })

    return merchants

def generate_transactions(customers, merchants):

    total_seconds = int(
        (END_DATE - START_DATE).total_seconds()
    )

    transactions = pd.DataFrame({
        "transaction_id": [
            f"TX-{i:08d}"
            for i in range(1, N_TRANSACTIONS + 1)
        ],

        "customer_id": rng.choice(
            customers["customer_id"],
            size=N_TRANSACTIONS
        ),

        "merchant_id": rng.choice(
            merchants["merchant_id"],
            size=N_TRANSACTIONS
        ),

        "amount": rng.lognormal(
            mean=4.2,
            sigma=1.1,
            size=N_TRANSACTIONS
        ).clip(0.01, 10_000).round(2),

        "currency": rng.choice(
            ["EUR", "USD", "GBP"],
            size=N_TRANSACTIONS,
            p=[0.60, 0.30, 0.10]
        ),

        "status": rng.choice(
            ["approved", "declined", "pending"],
            size=N_TRANSACTIONS,
            p=[0.90, 0.08, 0.02]
        ),

        "payment_method": rng.choice(
            [
                "credit_card",
                "debit_card",
                "bank_transfer"
            ],
            size=N_TRANSACTIONS
        ),

        "created_at": (
            START_DATE
            + pd.to_timedelta(
                rng.integers(
                    0,
                    total_seconds,
                    N_TRANSACTIONS
                ),
                unit="s"
            )
        )
    })

    return transactions

def generate_settlements(transactions, merchants):

    approved = transactions[
        transactions["status"] == "approved"
    ].copy()

    eligible = approved[
        rng.random(len(approved)) < 0.98
    ].copy()

    eligible = eligible.merge(
        merchants[["merchant_id", "fee_rate"]],
        on="merchant_id",
        how="left"
    )

    eligible["fee_amount"] = (
        eligible["amount"] * eligible["fee_rate"]
    ).round(2)

    eligible["settlement_amount"] = (
        eligible["amount"] - eligible["fee_amount"]
    ).round(2)

    eligible["settled_at"] = (
        eligible["created_at"]
        + pd.to_timedelta(
            rng.integers(1, 4, len(eligible)),
            unit="D"
        )
    )

    eligible["settlement_id"] = [
        f"ST-{i:08d}"
        for i in range(1, len(eligible) + 1)
    ]

    settlements = eligible[[
        "settlement_id",
        "transaction_id",
        "currency",
        "fee_amount",
        "settlement_amount",
        "settled_at"
    ]].copy()

    return settlements

def generate_chargebacks(transactions):

    eligible = transactions[
        (transactions["status"] == "approved")
        & (
            transactions["payment_method"].isin(
                ["credit_card", "debit_card"]
            )
        )
    ].copy()

    chargebacks = eligible[
        rng.random(len(eligible)) < 0.015
    ].copy()

    chargebacks["chargeback_id"] = [
        f"CB-{i:08d}"
        for i in range(1, len(chargebacks) + 1)
    ]

    chargebacks["reason"] = rng.choice(
        [
            "fraud",
            "product_not_received",
            "duplicate_charge",
            "unauthorized_payment"
        ],
        size=len(chargebacks)
    )

    chargebacks["chargeback_at"] = (
        chargebacks["created_at"]
        + pd.to_timedelta(
            rng.integers(5, 61, len(chargebacks)),
            unit="D"
        )
    )

    return chargebacks[[
        "chargeback_id",
        "transaction_id",
        "amount",
        "currency",
        "reason",
        "chargeback_at"
    ]].copy()

def inject_data_quality_issues(
    transactions,
    settlements
):

    transactions = transactions.copy()
    settlements = settlements.copy()

    # Duplicate transactions
    duplicates = transactions.sample(
        n=100,
        random_state=SEED
    )

    transactions = pd.concat(
        [transactions, duplicates],
        ignore_index=True
    )

    # Invalid transaction statuses
    invalid_status_indices = rng.choice(
        transactions.index[:N_TRANSACTIONS],
        size=30,
        replace=False
    )

    transactions.loc[
        invalid_status_indices,
        "status"
    ] = "unknown"

    # Invalid merchant references
    invalid_merchant_indices = rng.choice(
        transactions.index[:N_TRANSACTIONS],
        size=20,
        replace=False
    )

    transactions.loc[
        invalid_merchant_indices,
        "merchant_id"
    ] = 99999

    # Settlement amount discrepancies
    mismatch_indices = rng.choice(
        settlements.index,
        size=150,
        replace=False
    )

    settlements.loc[
        mismatch_indices,
        "settlement_amount"
    ] += 5.00

    return transactions, settlements

def main():

    customers = generate_customers()

    merchants = generate_merchants()

    transactions = generate_transactions(
        customers,
        merchants
    )

    settlements = generate_settlements(
        transactions,
        merchants
    )

    chargebacks = generate_chargebacks(
        transactions
    )

    transactions, settlements = (
        inject_data_quality_issues(
            transactions,
            settlements
        )
    )

    datasets = {
        "customers": customers,
        "merchants": merchants,
        "transactions": transactions,
        "settlements": settlements,
        "chargebacks": chargebacks
    }

    for name, dataframe in datasets.items():

        file_path = DATA_DIR / f"{name}.csv"

        dataframe.to_csv(
            file_path,
            index=False
        )

        print(
            f"{name}: "
            f"{len(dataframe):,} records generated"
        )

    print("\nData generation completed.")

if __name__ == "__main__":
    main()
