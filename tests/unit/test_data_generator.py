
import numpy as np
import pandas as pd
import pytest

from pandas.testing import assert_frame_equal

from data_generator import generate_data as generator


pytestmark = pytest.mark.unit


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture(autouse=True)
def reset_generator_seed(monkeypatch):

    monkeypatch.setattr(
        generator,
        "rng",
        np.random.default_rng(generator.SEED)
    )

    generator.fake.seed_instance(generator.SEED)


@pytest.fixture
def datasets(monkeypatch):

    monkeypatch.setattr(
        generator, "N_CUSTOMERS", 100
    )

    monkeypatch.setattr(
        generator, "N_MERCHANTS", 20
    )

    monkeypatch.setattr(
        generator, "N_TRANSACTIONS", 2000
    )

    customers = generator.generate_customers()

    merchants = generator.generate_merchants()

    transactions = generator.generate_transactions(
        customers,
        merchants
    )

    settlements = generator.generate_settlements(
        transactions,
        merchants
    )

    chargebacks = generator.generate_chargebacks(
        transactions
    )

    return {
        "customers": customers,
        "merchants": merchants,
        "transactions": transactions,
        "settlements": settlements,
        "chargebacks": chargebacks
    }


# ============================================================
# CUSTOMERS
# ============================================================

def test_customer_count(datasets):

    assert len(datasets["customers"]) == 100


def test_customer_ids_are_unique(datasets):

    customers = datasets["customers"]

    assert customers["customer_id"].is_unique

    assert customers["customer_id"].notna().all()


def test_customer_countries(datasets):

    allowed_countries = {
        "PT", "ES", "FR", "DE", "GB"
    }

    assert set(
        datasets["customers"]["country"]
    ).issubset(allowed_countries)


def test_customer_schema(datasets):

    assert datasets["customers"].columns.tolist() == [
        "customer_id",
        "customer_name",
        "country",
        "created_at"
    ]


# ============================================================
# MERCHANTS
# ============================================================

def test_merchant_count(datasets):

    assert len(datasets["merchants"]) == 20


def test_merchant_ids_are_unique(datasets):

    assert datasets[
        "merchants"
    ]["merchant_id"].is_unique


def test_merchant_fee_rates(datasets):

    assert datasets[
        "merchants"
    ]["fee_rate"].between(
        0.01,
        0.03
    ).all()


def test_merchant_categories(datasets):

    allowed_categories = {
        "electronics",
        "fashion",
        "food",
        "travel",
        "services"
    }

    assert set(
        datasets["merchants"]["category"]
    ).issubset(allowed_categories)


# ============================================================
# TRANSACTIONS
# ============================================================

def test_transaction_count(datasets):

    assert len(datasets["transactions"]) == 2000


def test_transaction_ids_are_unique(datasets):

    transactions = datasets["transactions"]

    assert transactions["transaction_id"].is_unique

    assert transactions[
        "transaction_id"
    ].str.fullmatch(r"TX-\d{8}").all()


def test_transaction_customer_references(datasets):

    assert datasets[
        "transactions"
    ]["customer_id"].isin(
        datasets["customers"]["customer_id"]
    ).all()


def test_transaction_merchant_references(datasets):

    assert datasets[
        "transactions"
    ]["merchant_id"].isin(
        datasets["merchants"]["merchant_id"]
    ).all()


def test_transaction_amounts(datasets):

    assert datasets[
        "transactions"
    ]["amount"].between(
        0.01,
        10000
    ).all()


def test_transaction_currencies(datasets):

    assert set(
        datasets["transactions"]["currency"]
    ).issubset({
        "EUR", "USD", "GBP"
    })


def test_transaction_statuses(datasets):

    assert set(
        datasets["transactions"]["status"]
    ).issubset({
        "approved",
        "declined",
        "pending"
    })


def test_transaction_payment_methods(datasets):

    assert set(
        datasets["transactions"]["payment_method"]
    ).issubset({
        "credit_card",
        "debit_card",
        "bank_transfer"
    })


def test_transaction_date_range(datasets):

    dates = datasets[
        "transactions"
    ]["created_at"]

    assert (dates >= generator.START_DATE).all()

    assert (dates < generator.END_DATE).all()


# ============================================================
# SETTLEMENTS
# ============================================================

def test_settlement_transaction_references(datasets):

    assert datasets[
        "settlements"
    ]["transaction_id"].isin(
        datasets["transactions"]["transaction_id"]
    ).all()


def test_settlement_ids_are_unique(datasets):

    assert datasets[
        "settlements"
    ]["settlement_id"].is_unique


def test_only_approved_transactions_are_settled(datasets):

    approved = datasets["transactions"].loc[
        datasets["transactions"]["status"] == "approved",
        "transaction_id"
    ]

    assert datasets[
        "settlements"
    ]["transaction_id"].isin(approved).all()


def test_settlement_amount_consistency(datasets):

    merged = datasets["settlements"].merge(
        datasets["transactions"][
            ["transaction_id", "amount"]
        ],
        on="transaction_id"
    )

    actual = (
        merged["settlement_amount"]
        + merged["fee_amount"]
    )

    np.testing.assert_allclose(
        actual,
        merged["amount"],
        atol=0.01,
        rtol=0
    )


def test_settlement_fee_calculation(datasets):

    transactions = datasets["transactions"].merge(
        datasets["merchants"][
            ["merchant_id", "fee_rate"]
        ],
        on="merchant_id"
    )

    merged = datasets["settlements"].merge(
        transactions[
            [
                "transaction_id",
                "amount",
                "fee_rate"
            ]
        ],
        on="transaction_id"
    )

    expected_fees = (
        merged["amount"] * merged["fee_rate"]
    ).round(2)

    np.testing.assert_allclose(
        merged["fee_amount"],
        expected_fees,
        atol=0.000001,
        rtol=0
    )


def test_settlement_date_range(datasets):

    merged = datasets["settlements"].merge(
        datasets["transactions"][
            ["transaction_id", "created_at"]
        ],
        on="transaction_id"
    )

    delay = (
        merged["settled_at"]
        - merged["created_at"]
    ).dt.days

    assert delay.between(1, 3).all()


# ============================================================
# CHARGEBACKS
# ============================================================

def test_chargeback_ids_are_unique(datasets):

    assert datasets[
        "chargebacks"
    ]["chargeback_id"].is_unique


def test_chargeback_transaction_references(datasets):

    assert datasets[
        "chargebacks"
    ]["transaction_id"].isin(
        datasets["transactions"]["transaction_id"]
    ).all()


def test_chargeback_eligibility(datasets):

    merged = datasets["chargebacks"].merge(
        datasets["transactions"][
            [
                "transaction_id",
                "status",
                "payment_method"
            ]
        ],
        on="transaction_id"
    )

    assert not merged.empty

    assert (merged["status"] == "approved").all()

    assert merged["payment_method"].isin(
        ["credit_card", "debit_card"]
    ).all()


def test_chargeback_amounts(datasets):

    merged = datasets["chargebacks"].merge(
        datasets["transactions"][
            ["transaction_id", "amount"]
        ],
        on="transaction_id",
        suffixes=("_chargeback", "_transaction")
    )

    np.testing.assert_allclose(
        merged["amount_chargeback"],
        merged["amount_transaction"]
    )


def test_chargeback_date_range(datasets):

    merged = datasets["chargebacks"].merge(
        datasets["transactions"][
            ["transaction_id", "created_at"]
        ],
        on="transaction_id"
    )

    delay = (
        merged["chargeback_at"]
        - merged["created_at"]
    ).dt.days

    assert delay.between(5, 60).all()


# ============================================================
# INTENTIONAL DATA QUALITY ISSUES
# ============================================================

def test_injected_transaction_duplicates(datasets):

    transactions, _ = (
        generator.inject_data_quality_issues(
            datasets["transactions"],
            datasets["settlements"]
        )
    )

    assert len(transactions) == 2100

    assert transactions[
        "transaction_id"
    ].duplicated().sum() == 100


def test_injected_invalid_statuses(datasets):

    transactions, _ = (
        generator.inject_data_quality_issues(
            datasets["transactions"],
            datasets["settlements"]
        )
    )

    assert (
        transactions["status"] == "unknown"
    ).sum() == 30


def test_injected_invalid_merchants(datasets):

    transactions, _ = (
        generator.inject_data_quality_issues(
            datasets["transactions"],
            datasets["settlements"]
        )
    )

    assert (
        transactions["merchant_id"] == 99999
    ).sum() == 20


def test_injected_settlement_mismatches(datasets):

    _, settlements = (
        generator.inject_data_quality_issues(
            datasets["transactions"],
            datasets["settlements"]
        )
    )

    differences = (
        settlements["settlement_amount"]
        - datasets["settlements"]["settlement_amount"]
    )

    changed = differences[
        ~np.isclose(differences, 0)
    ]

    assert len(changed) == 150

    np.testing.assert_allclose(
        changed,
        5.00
    )


def test_injection_does_not_modify_original_data(datasets):

    original_transactions = (
        datasets["transactions"].copy(deep=True)
    )

    original_settlements = (
        datasets["settlements"].copy(deep=True)
    )

    generator.inject_data_quality_issues(
        datasets["transactions"],
        datasets["settlements"]
    )

    assert_frame_equal(
        datasets["transactions"],
        original_transactions
    )

    assert_frame_equal(
        datasets["settlements"],
        original_settlements
    )


# ============================================================
# REPRODUCIBILITY
# ============================================================

def test_customer_generation_is_reproducible(monkeypatch):

    monkeypatch.setattr(
        generator,
        "N_CUSTOMERS",
        20
    )

    def generate():

        monkeypatch.setattr(
            generator,
            "rng",
            np.random.default_rng(generator.SEED)
        )

        generator.fake.seed_instance(
            generator.SEED
        )

        return generator.generate_customers()

    first = generate()

    second = generate()

    assert_frame_equal(
        first,
        second
    )
