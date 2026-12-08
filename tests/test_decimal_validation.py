"""Exact value and verified snapshot acceptance with small Parquet fixtures."""

from contextlib import closing
from decimal import Decimal, localcontext
from hashlib import sha256

import duckdb
import pytest

from finopsflow_analytics import decimal_validation as dv
from finopsflow_analytics.billing_schema import BILLING_FIELDS
from finopsflow_analytics.manifest_validation import ManifestEntry, ManifestError


@pytest.mark.parametrize(("source_field", "integer_digits", "scale"), [
    ("BilledCost", 11, 13), ("EffectiveCost", 11, 13), ("ListCost", 11, 13),
    ("ContractedCost", 11, 13), ("PricingQuantity", 11, 13), ("ContractedUnitPrice", 6, 12),
    ("ListUnitPrice", 7, 19), ("ConsumedQuantity", 18, 17),
])
def test_exact_field_boundaries_ignore_ambient_decimal_precision(source_field, integer_digits, scale):
    maximum = "9" * integer_digits + "." + "9" * scale
    unit = "0." + "0" * (scale - 1) + "1"
    with localcontext() as environment:
        environment.prec = 2
        for token in (maximum, "-" + maximum, unit, "-" + unit, "+000" + maximum + "00"):
            result = dv.validate_decimal(source_field, token)
            assert result.classification is None
            assert result.value == Decimal(token)
            assert result.value.as_tuple().exponent == -scale
            assert result.raw_token == token
        for token in ("1" + "0" * integer_digits, "-1" + "0" * integer_digits):
            assert dv.validate_decimal(source_field, token).classification == "overflow"
        for token in (unit + "1", "-" + unit + "1", maximum + "9"):
            rejected = dv.validate_decimal(source_field, token)
            assert rejected.classification == "excess_fractional_scale"
            assert rejected.raw_token == token and rejected.value is None


def test_signed_zero_exact_integer_and_typed_evidence():
    for incoming in ("-000.000", Decimal("-0E-999999999"), "0", "+0.00", 0, -7):
        result = dv.validate_decimal("BilledCost", incoming)
        assert result.classification is None and result.value == Decimal(incoming)
        assert result.value.is_signed() == Decimal(incoming).is_signed()
        assert result.value.as_tuple().exponent == -13
        if isinstance(incoming, str):
            assert result.raw_token == incoming and result.typed_value is None
        else:
            assert result.typed_value is incoming and result.raw_token is None
    typed = Decimal("1.120000000000000000")
    result = dv.validate_decimal("BilledCost", typed)
    assert result.value.as_tuple().exponent == -13
    assert result.typed_value is typed
    assert result.typed_value.as_tuple().exponent == -18
    assert result.raw_token is None
    assert dv.validate_decimal("BilledCost", 1 << 4096).classification == "overflow"


@pytest.mark.parametrize(("value", "classification"), [
    (None, "sql_null"),
    ("", "empty_string"),
    (" \t", "whitespace_only"),
    ("NULL", "literal_null_upper"),
    ("null", "literal_null_lower"),
    ("Null", "invalid_numeric_text"),
    (" 1", "invalid_numeric_text"),
    (".5", "invalid_numeric_text"),
    ("1.", "invalid_numeric_text"),
    ("1,234", "invalid_numeric_text"),
    ("١.٢", "invalid_numeric_text"),
    ("1e-999999999", "unsupported_scientific_notation"),
    (Decimal("1E-999999999"), "excess_fractional_scale"),
    (Decimal("1E+999999999"), "overflow"),
    ("1" * 257, "token_too_long"),
    ("NaN", "non_finite"),
    ("+Infinity", "non_finite"),
    (Decimal("-Infinity"), "non_finite"),
    (Decimal("sNaN"), "non_finite"),
    (float("nan"), "floating_point"),
    (float("inf"), "floating_point"),
    (-0.25, "floating_point"),
    (True, "unsupported_type"),
    (b"1.0", "unsupported_type"),
])
def test_rejected_values_are_classified_and_never_substituted(value, classification):
    result = dv.validate_decimal("BilledCost", value)
    assert result.value is None
    assert result.classification == classification
    assert result.raw_token == (value if isinstance(value, str) else None)
    if isinstance(value, Decimal):
        assert result.typed_value is value


@pytest.fixture
def billing_fixtures(tmp_path):
    landing, scratch = tmp_path / "landing", tmp_path / "scratch"
    landing.mkdir()
    scratch.mkdir()

    def write(name, *, count=2):
        fields = {source: "NULL::VARCHAR" for source, _, _ in BILLING_FIELDS}
        fields.update({
            "BilledCost": "CASE WHEN i=0 THEN '+00012.50000000000000' ELSE 'private-invalid-token' END",
            "EffectiveCost": "CASE WHEN i=0 THEN 'NULL' ELSE '0.00000000000001' END",
            "ListCost": "CASE WHEN i=0 THEN '' ELSE NULL END",
            "ContractedCost": "'null'",
            "ListUnitPrice": "'0'::DECIMAL(26,19)",
            "ConsumedQuantity": "'-999999999999999999.99999999999999999'::DECIMAL(35,17)",
            "ChargePeriodStart": "'2026-12-08 04:00:00'",
            "ChargePeriodEnd": "'unresolved period'",
            "Tags": "'{broken'",
            "logical_csv_record_ordinal": "(? - i)::BIGINT",
        })
        projection = ", ".join(f'{value} AS "{source}"' for source, value in fields.items())
        path = landing / name
        with closing(duckdb.connect(config={"threads": 1, "memory_limit": "256MB"})) as reader:
            reader.execute(f"COPY (SELECT {projection} FROM range(?) t(i)) TO ? (FORMAT PARQUET)",
                           [count, count, path.as_posix()])
        data = path.read_bytes()
        return ManifestEntry(name, "fixture", sha256(name.encode()).hexdigest(), sha256(data).hexdigest(), len(data))

    return landing, scratch, write


def records(landing, scratch, *entries):
    return dv.validated_financial_records(landing, scratch, entries, max_total_bytes=8 << 20, min_free_bytes=0)


def test_streams_verified_snapshots_with_deterministic_issue_lineage(billing_fixtures, monkeypatch):
    landing, scratch, write = billing_fixtures
    monkeypatch.setattr(dv, "_READ_ROWS", 1)
    second, first = write("b.parquet"), write("a.parquet")
    with records(landing, scratch, second, first) as stream:
        (landing / first.path).write_bytes(b"producer replaced original")
        actual = list(stream)
    assert not list(scratch.iterdir())
    assert [(row.source.path, row.ordinal) for row in actual] == [
        ("a.parquet", 1), ("a.parquet", 2), ("b.parquet", 1), ("b.parquet", 2),
    ]
    for row in actual:
        assert row.source == (first if row.source.path == first.path else second)
        assert row.source.artifact_sha256 != row.source.original_file_sha256
        values = {result.source_field: result for result in row.fields}
        assert values["ConsumedQuantity"].value == Decimal("-999999999999999999.99999999999999999")
        assert values["ConsumedQuantity"].raw_token is None
        assert values["ConsumedQuantity"].typed_value == values["ConsumedQuantity"].value
        assert values["ListUnitPrice"].value.is_zero()
        assert values["ListCost"].classification == ("sql_null" if row.ordinal == 1 else "empty_string")
        assert values["ContractedCost"].classification == "literal_null_lower"
        raw = dict(row.raw_timestamps_and_tags)
        assert (raw["ChargePeriodStart"], raw["ChargePeriodEnd"], raw["Tags"]) == (
            "2026-12-08 04:00:00", "unresolved period", "{broken",
        )
        expected = ["ContractedCost", "ContractedUnitPrice", "EffectiveCost", "ListCost", "PricingQuantity"]
        if row.ordinal == 1:
            expected.insert(0, "BilledCost")
        assert [issue.result.source_field for issue in row.issues] == expected
        assert all(issue.ordinal == row.ordinal and issue.source == row.source and issue.rule == "exact_decimal_v1"
                   for issue in row.issues)
        if row.ordinal == 1:
            assert values["BilledCost"].raw_token == "private-invalid-token"
            assert "private-invalid-token" not in repr(row.issues)
            assert values["EffectiveCost"].classification == "excess_fractional_scale"
        else:
            assert values["BilledCost"].raw_token == "+00012.50000000000000"
            assert values["BilledCost"].value == Decimal("12.5")
            assert values["EffectiveCost"].classification == "literal_null_upper"


def test_empty_artifact_and_consumer_failure_close_readers(billing_fixtures):
    landing, scratch, write = billing_fixtures
    empty, populated = write("a.parquet", count=0), write("b.parquet")
    with pytest.raises(RuntimeError, match="consumer"):
        with records(landing, scratch, empty, populated) as stream:
            assert next(stream).source == populated
            raise RuntimeError("consumer failed")
    assert not list(scratch.iterdir())
    assert next(stream, None) is None


def test_manifest_failure_never_starts_financial_reader(billing_fixtures, monkeypatch):
    landing, scratch, write = billing_fixtures
    entry = write("a.parquet")
    (landing / entry.path).write_bytes(b"producer replaced original")
    monkeypatch.setattr(dv, "_financial_records", lambda *_: pytest.fail("unverified input reached the reader"))
    with pytest.raises(ManifestError, match="size"):
        with records(landing, scratch, entry):
            pytest.fail("unverified input was exposed")
    assert not list(scratch.iterdir())
