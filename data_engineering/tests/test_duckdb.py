
# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import duckdb
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PARQUET_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "focus_sample_focus1.parquet"
)

# Skip this test-only suite when its optional fixture is unavailable.
pytestmark = pytest.mark.skipif(
    not PARQUET_FILE.exists(),
    reason="TEST_ONLY fixture is unavailable: focus_sample_focus1.parquet"
)


def query(sql, parameters=None):
    con = duckdb.connect()

    try:
        return con.execute(
            sql,
            parameters or []
        ).fetchone()
    finally:
        con.close()


def test_parquet_file_exists():
    assert PARQUET_FILE.exists()


def test_record_count():
    result = query(
        "SELECT COUNT(*) FROM read_parquet(?)",
        [str(PARQUET_FILE)]
    )

    assert result[0] == 1000


def test_required_columns_exist():
    con = duckdb.connect()

    try:
        result = con.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(PARQUET_FILE)]
        ).fetchall()

        columns = {row[0] for row in result}

        required = {
            "BilledCost",
            "EffectiveCost",
            "BillingCurrency",
            "ChargeCategory",
            "ChargeFrequency",
            "ServiceName",
            "x_Id"
        }

        assert required.issubset(columns)

    finally:
        con.close()


def test_charge_frequency_values():
    result = query(
        """
        SELECT COUNT(*)
        FROM read_parquet(?)
        WHERE ChargeFrequency IS NULL
           OR ChargeFrequency NOT IN (
               'One-Time',
               'Recurring',
               'Usage-Based'
           )
        """,
        [str(PARQUET_FILE)]
    )

    assert result[0] == 0


def test_mandatory_fields_not_null():
    result = query(
        """
        SELECT COUNT(*)
        FROM read_parquet(?)
        WHERE BilledCost IS NULL
           OR EffectiveCost IS NULL
           OR BillingAccountId IS NULL
           OR BillingCurrency IS NULL
           OR ChargeCategory IS NULL
        """,
        [str(PARQUET_FILE)]
    )

    assert result[0] == 0


def test_custom_identifier_is_unique():
    result = query(
        """
        SELECT COUNT(*) - COUNT(DISTINCT x_Id)
        FROM read_parquet(?)
        """,
        [str(PARQUET_FILE)]
    )

    assert result[0] == 0
