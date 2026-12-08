"""Fixture acceptance for the verified Parquet boundary."""

from contextlib import closing
from dataclasses import replace
from hashlib import sha256

import duckdb
import pytest

from finopsflow_analytics import parquet_validation as pv
from finopsflow_analytics.billing_schema import BILLING_FIELDS
from finopsflow_analytics.manifest_validation import ManifestEntry, ManifestError


class ParquetFixture:
    def __init__(self, tmp_path):
        self.landing = tmp_path / "landing"
        self.scratch = tmp_path / "scratch"
        self.landing.mkdir()
        self.scratch.mkdir()

    def artifact(self, name, *, overrides=None, omit=(), extra=(), count=2):
        columns = {
            name: f"NULL::{kind if kind.startswith('DECIMAL(') else 'VARCHAR'}"
            for name, _, kind in BILLING_FIELDS
        }
        columns.update({
            "Id": "'same-id'::VARCHAR",
            "ChargePeriodStart": "'2026-12-08 04:00:00'::VARCHAR",
            "Tags": "'NULL'::VARCHAR",
            "logical_csv_record_ordinal": "(i + 1)::BIGINT",
        } | (overrides or {}))
        projection = ", ".join(
            f'{expression} AS "{column}"'
            for column, expression in [*columns.items(), *extra] if column not in omit
        )
        target = self.landing / name
        with closing(duckdb.connect(config={"threads": 1, "memory_limit": "256MB"})) as connection:
            connection.execute(f"COPY (SELECT {projection} FROM range(?) t(i)) TO ? (FORMAT PARQUET)", [count, str(target)])
        return self.entry(name)

    def entry(self, name):
        data = (self.landing / name).read_bytes()
        return ManifestEntry(name, "sample", sha256(name.encode()).hexdigest(), sha256(data).hexdigest(), len(data))

    def validate(self, *entries, **kwargs):
        return pv.validated_parquet(
            self.landing, self.scratch, entries, **({"max_total_bytes": 8 << 20, "min_free_bytes": 0} | kwargs)
        )


@pytest.fixture
def fixture(tmp_path):
    return ParquetFixture(tmp_path)


def test_valid_fixture_preserves_values_and_uses_verified_snapshot(fixture):
    original_hash = sha256(b"original CSV").hexdigest()
    entry = fixture.artifact("a.parquet", overrides={
        "BilledCost": "CASE WHEN i=0 THEN '-7.125'::DECIMAL(24,13) ELSE NULL END",
        "EffectiveCost": "'0.010000000000000'::VARCHAR",
        "source_namespace": "'sample'::VARCHAR",
        "original_file_sha256": f"'{original_hash}'::VARCHAR",
    })
    entry = replace(entry, original_file_sha256=original_hash)
    with fixture.validate(entry) as (artifact,):
        assert artifact.entry.original_file_sha256 != artifact.entry.artifact_sha256
        assert artifact.row_count == 2
        assert dict(artifact.source_types)["BilledCost"] == "DECIMAL(24,13)"
        assert dict(artifact.source_types)["EffectiveCost"] == "VARCHAR"
        assert artifact.lineage_fields == ("logical_csv_record_ordinal", "source_namespace", "original_file_sha256")
        assert artifact.staged_path != fixture.landing / entry.path
        (fixture.landing / entry.path).write_bytes(b"producer replaced the original")
        with closing(duckdb.connect(config={"threads": 1})) as connection:
            values = connection.execute("""
                SELECT Id, CAST(BilledCost AS VARCHAR), EffectiveCost, Tags, ChargePeriodStart
                FROM read_parquet(?) ORDER BY logical_csv_record_ordinal
            """, [str(artifact.staged_path)]).fetchall()
        assert values == [
            ("same-id", "-7.1250000000000", "0.010000000000000", "NULL", "2026-12-08 04:00:00"),
            ("same-id", None, "0.010000000000000", "NULL", "2026-12-08 04:00:00"),
        ]
    assert not artifact.staged_path.exists()
    assert not list(fixture.scratch.iterdir())


def test_zero_rows_optional_id_and_deterministic_order(fixture):
    empty = fixture.artifact("Z.parquet", count=0, omit=("Id",))
    full = fixture.artifact("a.parquet")
    with fixture.validate(empty, full) as artifacts:
        assert [artifact.entry.path for artifact in artifacts] == ["a.parquet", "Z.parquet"]
        assert [artifact.row_count for artifact in artifacts] == [2, 0]
        assert [name for name, _ in artifacts[1].source_types] == [name for name, _, _ in BILLING_FIELDS if name != "Id"]
        assert artifacts[1].lineage_fields == ("logical_csv_record_ordinal",)


def test_zero_byte_artifact_fails_manifest_boundary(fixture):
    (fixture.landing / "empty.parquet").touch()
    with pytest.raises(ManifestError, match="size"):
        with fixture.validate(fixture.entry("empty.parquet")):
            pytest.fail("a zero-byte file was exposed")
    assert not list(fixture.scratch.iterdir())


@pytest.mark.parametrize(("damage", "message"), [
    ("signature", "signature"),
    ("truncate", "signature"),
    ("footer", "unreadable Parquet"),
    ("oversized_footer", "footer limit"),
    ("page", "unreadable Parquet"),
])
def test_corrupt_files_fail_even_with_matching_manifest_digest(fixture, damage, message):
    entry = fixture.artifact("a.parquet")
    path = fixture.landing / entry.path
    data = path.read_bytes()
    footer = int.from_bytes(data[-8:-4], "little")
    if damage == "signature":
        damaged = b"a text file with a .parquet suffix"
    elif damage == "truncate":
        damaged = data[:-3]
    elif damage == "footer":
        damaged = data[:-8-footer] + b"\x00" * footer + data[-8:]
    elif damage == "oversized_footer":
        size = (1 << 20) + 1
        damaged = b"PAR1" + b"\x00" * size + size.to_bytes(4, "little") + b"PAR1"
    else:
        damaged = data[:4] + b"\x00" * (len(data) - footer - 12) + data[-8-footer:]
    path.write_bytes(damaged)
    with pytest.raises(pv.ParquetValidationError, match=message) as error:
        with fixture.validate(fixture.entry(entry.path)):
            pytest.fail("invalid content was exposed")
    assert str(fixture.landing) not in str(error.value)
    assert not list(fixture.scratch.iterdir())


@pytest.mark.parametrize(("overrides", "omit", "extra", "message"), [
    ({}, ("ServiceName",), (), "missing required column ServiceName"),
    ({}, ("logical_csv_record_ordinal",), (), "missing required column logical_csv_record_ordinal"),
    ({}, (), (("Extra", "1"),), "unexpected Parquet columns"),
    ({}, ("ServiceName",), (("servicename", "'case mismatch'"),), "exact spelling"),
    ({"Tags": "['nested']"}, (), (), "flat|schema width"),
    ({"BilledCost": "1.2::DOUBLE"}, (), (), "incompatible Parquet type for BilledCost"),
    ({"ListUnitPrice": "1::DECIMAL(24,13)"}, (), (), "incompatible Parquet type for ListUnitPrice"),
    ({"ChargePeriodStart": "TIMESTAMP '2026-12-08 04:00:00'"}, (), (), "incompatible Parquet type for ChargePeriodStart"),
    ({"logical_csv_record_ordinal": "'1'::VARCHAR"}, (), (), "incompatible Parquet type for logical_csv_record_ordinal"),
])
def test_schema_rejects_missing_unapproved_or_incompatible_columns(fixture, overrides, omit, extra, message):
    entry = fixture.artifact("a.parquet", overrides=overrides, omit=omit, extra=extra)
    with pytest.raises(pv.ParquetValidationError, match=message):
        with fixture.validate(entry):
            pytest.fail("incompatible schema was exposed")


def test_case_ambiguous_names_are_rejected_before_reader_auto_renames(fixture):
    entry = fixture.artifact("a.parquet", extra=(("XkuId", "'alias'"),))
    path = fixture.landing / entry.path
    data = path.read_bytes()
    assert b"XkuId" in data
    path.write_bytes(data.replace(b"XkuId", b"skuId"))
    with pytest.raises(pv.ParquetValidationError, match="case-ambiguous"):
        with fixture.validate(fixture.entry(entry.path)):
            pytest.fail("ambiguous columns were exposed")


@pytest.mark.parametrize(("overrides", "message"), [
    ({"logical_csv_record_ordinal": "NULL::BIGINT"}, "positive and non-null"),
    ({"logical_csv_record_ordinal": "i::BIGINT"}, "positive and non-null"),
    ({"logical_csv_record_ordinal": "1::BIGINT"}, "duplicate logical record ordinal"),
    ({"source_namespace": "CASE WHEN i=1 THEN 'different' ELSE 'sample' END"}, "conflicts with manifest source_namespace"),
    ({"original_file_sha256": "NULL::VARCHAR"}, "conflicts with manifest original_file_sha256"),
    ({"original_file_sha256": "repeat('0', 64)"}, "conflicts with manifest original_file_sha256"),
])
def test_invalid_record_lineage_fails_closed(fixture, overrides, message):
    entry = fixture.artifact("a.parquet", overrides=overrides)
    with pytest.raises(pv.ParquetValidationError, match=message):
        with fixture.validate(entry):
            pytest.fail("invalid lineage was exposed")


def test_duplicate_manifest_source_identity_is_rejected(fixture):
    first = fixture.artifact("a.parquet")
    second = fixture.artifact("b.parquet")
    second = replace(second, original_file_sha256=first.original_file_sha256)
    with pytest.raises(ManifestError, match="duplicate original-source identity"):
        with fixture.validate(first, second):
            pytest.fail("duplicate source identity was exposed")


def test_invalid_second_artifact_cleans_up_without_exposing_first(fixture):
    first = fixture.artifact("a.parquet")
    second = fixture.artifact("b.parquet", omit=("ServiceName",))
    with pytest.raises(pv.ParquetValidationError, match=r"b\.parquet: missing"):
        with fixture.validate(second, first):
            pytest.fail("a partial batch was exposed")
    assert not list(fixture.scratch.iterdir())


def test_unverified_artifact_is_never_sent_to_duckdb(fixture, monkeypatch):
    entry = fixture.artifact("a.parquet")
    (fixture.landing / entry.path).write_bytes(b"modified")
    monkeypatch.setattr(pv, "_validate", lambda *_: pytest.fail("manifest verification was bypassed"))
    with pytest.raises(ManifestError, match="size|SHA-256"):
        with fixture.validate(entry):
            pytest.fail("unverified artifact was exposed")


def test_reader_allows_only_staged_path_and_never_opens_database_file(fixture, monkeypatch):
    entry = fixture.artifact("a.parquet")
    original_connect = duckdb.connect
    original_schema = pv._schema
    opened = []

    def connect(*args, **kwargs):
        assert not args and "database" not in kwargs
        opened.append(kwargs["config"])
        return original_connect(*args, **kwargs)

    def schema(connection, path):
        assert path != (fixture.landing / entry.path).as_posix()
        with pytest.raises(duckdb.PermissionException):
            connection.execute("SELECT * FROM read_parquet(?)", [(fixture.landing / entry.path).as_posix()])
        return original_schema(connection, path)

    monkeypatch.setattr(pv.duckdb, "connect", connect)
    monkeypatch.setattr(pv, "_schema", schema)
    with fixture.validate(entry):
        assert len(opened) == 1
    assert not list(fixture.scratch.iterdir())


def test_batch_row_budget_is_checked_before_exposure(fixture, monkeypatch):
    first = fixture.artifact("a.parquet")
    second = fixture.artifact("b.parquet")
    monkeypatch.setattr(pv, "_MAX_BATCH_ROWS", 3)
    with pytest.raises(pv.ParquetValidationError, match="row limits"):
        with fixture.validate(first, second):
            pytest.fail("over-budget batch was exposed")
    assert not list(fixture.scratch.iterdir())


def test_cumulative_decoded_budget_rejects_before_scanning_over_budget_member(fixture, monkeypatch):
    first = fixture.artifact("a.parquet")
    second = fixture.artifact("b.parquet")
    with fixture.validate(first, second) as accepted:
        budget = sum(artifact.decoded_bytes for artifact in accepted) - 1
    scan = pv._verify_rows
    seen = []

    def capture(connection, path, artifact, *args):
        seen.append(artifact.entry.path)
        scan(connection, path, artifact, *args)

    monkeypatch.setattr(pv, "_verify_rows", capture)
    with pytest.raises(pv.ParquetValidationError, match="b.parquet:.*decoded byte budget"):
        with fixture.validate(second, first, max_decoded_bytes=budget):
            pytest.fail("over-budget batch was exposed")
    assert seen == ["a.parquet"]
    assert not list(fixture.scratch.iterdir())


def test_consumer_exception_closes_verified_context(fixture):
    entry = fixture.artifact("a.parquet")
    with pytest.raises(RuntimeError, match="consumer"):
        with fixture.validate(entry) as (artifact,):
            assert artifact.staged_path.is_file()
            raise RuntimeError("consumer failed")
    assert not artifact.staged_path.exists()
    assert not list(fixture.scratch.iterdir())
