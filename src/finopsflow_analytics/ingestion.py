"""Transactional writer for bounded, disposable billing fixtures."""

from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID, uuid4

import duckdb

from .billing_schema import BILLING_FIELDS, _V1_NAME, _V1_VERSION, _v1_checksum
from .database import AnalyticsError, DatabaseConfig, connect_database
from .decimal_validation import FinancialIssue, FinancialRecord, _RULE, _financial_records
from .manifest_validation import ManifestEntry, parse_manifest
from .parquet_validation import validated_parquet

_MAX_ARTIFACTS = 16
_MAX_FIXTURE_BYTES = 8 << 20
_MAX_ROWS = 256
_SCHEMA_VERSION = "fixture-parquet-manifest-v1"
_ISSUE_SCOPE = "fixture_ingestion"
_SOURCE_COLUMNS = tuple(
    (source, column.removesuffix("_local") + "_raw" if kind == "TIMESTAMP" else "tags_raw" if kind == "JSON" else column)
    for source, column, kind in BILLING_FIELDS
)
_DECIMALS = tuple(source for source, _, kind in BILLING_FIELDS if kind.startswith("DECIMAL("))
_TEXT = tuple(source for source, _ in _SOURCE_COLUMNS if source not in _DECIMALS)
_CHARGE_COLUMNS = ("source_file_id", "run_id", "logical_record_ordinal", *(column for _, column in _SOURCE_COLUMNS))
_CHARGE_INSERT = (
    f"INSERT INTO stg.billing_charges ({', '.join(_CHARGE_COLUMNS)}) "
    f"VALUES ({', '.join('?' for _ in _CHARGE_COLUMNS)})"
)


class FixtureIngestionError(RuntimeError):
    """A fixture batch could not safely be published."""


class ValidationRejected(FixtureIngestionError):
    """The batch contained financial evidence that the fixture policy does not accept."""

    def __init__(self, issues: tuple[FinancialIssue, ...]):
        self.issues = issues
        super().__init__(f"fixture batch rejected by the financial policy ({len(issues)} issue(s))")


class ReplayRefused(FixtureIngestionError):
    """An existing original cannot be safely replayed using the v1 ledger."""

    def __init__(self, incoming: ManifestEntry, *, locator_changed: bool):
        self.incoming = incoming
        self.reason = "conflicting_artifact_locator" if locator_changed else "unverifiable_replay"
        message = (
            "the original identity already has a different artifact locator"
            if locator_changed else
            "the original identity is registered but v1 cannot verify the artifact digest or size"
        )
        super().__init__(f"{incoming.path}: {message}")


@dataclass(frozen=True, slots=True)
class PublishedSource:
    entry: ManifestEntry
    source_file_id: UUID
    run_id: UUID
    records: tuple[FinancialRecord, ...] = field(repr=False)
    issue_count: int


def _check_fixture_target(config: DatabaseConfig, scratch_root: Path) -> None:
    # The active project database and backups are never designated fixture.duckdb.
    scratch = scratch_root.resolve()
    expected = scratch / "fixture.duckdb"
    spill = config.temp_directory.resolve()
    if (
        config.path.resolve() != expected
        or not config.path.is_file()
        or config.path.stat().st_nlink != 1
        or not spill.is_relative_to(scratch)
        or spill == scratch
        or (config.threads, config.memory_limit.upper(), config.max_temp_directory_size.upper()) != (1, "256MB", "2GB")
    ):
        raise FixtureIngestionError("use an existing private scratch fixture.duckdb and the fixture resource settings")


def _prepare(
    landing: Path, scratch: Path, entries: tuple[ManifestEntry, ...], max_total_bytes: int,
) -> tuple[tuple[ManifestEntry, tuple[FinancialRecord, ...]], ...]:
    if len(entries) > _MAX_ARTIFACTS or type(max_total_bytes) is not int or not 1 <= max_total_bytes <= _MAX_FIXTURE_BYTES:
        raise FixtureIngestionError("fixture artifact count or byte budget exceeded")

    with validated_parquet(
        landing, scratch, entries, max_total_bytes=max_total_bytes,
        max_rows=_MAX_ROWS, max_decoded_bytes=_MAX_FIXTURE_BYTES,
    ) as artifacts:
        sources = []
        rejected = []
        for artifact in artifacts:
            with closing(_financial_records((artifact,))) as reader:
                records = tuple(reader)
            if len(records) != artifact.row_count:
                raise FixtureIngestionError("financial reader row count disagrees with validated Parquet")
            rejected.extend(
                issue for record in records for issue in record.issues
                if issue.result.classification != "sql_null"
            )
            sources.append((artifact.entry, records))
        if rejected:
            raise ValidationRejected(tuple(rejected))
        return tuple(sources)


def _register_source(connection: duckdb.DuckDBPyConnection, entry: ManifestEntry) -> UUID:
    source_file_id = uuid4()
    connection.execute("""
        INSERT INTO meta.source_files
            (source_file_id, source_namespace, original_file_sha256, source_locator, source_schema_version)
        VALUES (?, ?, ?, ?, ?)
    """, [source_file_id, entry.source_namespace, entry.original_file_sha256, entry.path, _SCHEMA_VERSION])
    return source_file_id


def _register_run(connection: duckdb.DuckDBPyConnection, source_file_id: UUID) -> UUID:
    run_id = uuid4()
    connection.execute("""
        INSERT INTO meta.ingestion_runs (run_id, source_file_id, status)
        VALUES (?, ?, 'pending')
    """, [run_id, source_file_id])
    return run_id


def _verify_lineage(
    connection: duckdb.DuckDBPyConnection, entry: ManifestEntry, source_file_id: UUID, run_id: UUID,
    records: tuple[FinancialRecord, ...],
) -> None:
    actual = connection.execute("""
        SELECT f.source_namespace, f.original_file_sha256, r.status
        FROM meta.source_files f JOIN meta.ingestion_runs r USING (source_file_id)
        WHERE f.source_file_id = ? AND r.run_id = ?
    """, [source_file_id, run_id]).fetchone()
    if actual != (entry.source_namespace, entry.original_file_sha256, "pending"):
        raise FixtureIngestionError("source file and run lineage do not match the verified fixture")
    seen = set()
    for record in records:
        if record.source != entry or type(record.ordinal) is not int or record.ordinal <= 0 or record.ordinal in seen:
            raise FixtureIngestionError("invalid or duplicate verified record identity")
        seen.add(record.ordinal)
        if (
            tuple(result.source_field for result in record.fields) != _DECIMALS
            or tuple(name for name, _ in record.source_text) != _TEXT
            or any(
                not (
                    result.classification == "sql_null" and result.value is None
                    or result.classification is None and result.value is not None
                )
                for result in record.fields
            )
        ):
            raise FixtureIngestionError("fixture record does not match the exact validation contract")


def _insert_charges(
    connection: duckdb.DuckDBPyConnection, source_file_id: UUID, run_id: UUID, records: tuple[FinancialRecord, ...],
) -> None:
    rows = []
    for record in records:
        values = dict(record.source_text)
        values.update((result.source_field, result.value) for result in record.fields)
        rows.append((source_file_id, run_id, record.ordinal, *(values[source] for source, _ in _SOURCE_COLUMNS)))
    if rows:
        connection.executemany(_CHARGE_INSERT, rows)


def _issue_rows(
    entry: ManifestEntry, source_file_id: UUID, run_id: UUID, records: tuple[FinancialRecord, ...],
) -> tuple[tuple, ...]:
    rows = []
    for record in records:
        for issue in record.issues:
            result = issue.result
            if (
                issue.source != entry or issue.ordinal != record.ordinal or issue.rule != _RULE
                or result not in record.fields or result.source_field not in _DECIMALS
                or result.classification != "sql_null"
            ):
                raise FixtureIngestionError("invalid fixture quality issue lineage or rule")
            rows.append((run_id, source_file_id, record.ordinal, result.source_field, "sql_null", issue.rule,
                         "info", _ISSUE_SCOPE, "sql_null"))
    return tuple(rows)


def _insert_issues(connection: duckdb.DuckDBPyConnection, rows: tuple[tuple, ...]) -> None:
    if rows:
        connection.executemany("""
            INSERT INTO stg.billing_issues
                (run_id, source_file_id, logical_record_ordinal, field_name, rule_code,
                 rule_version, severity, affected_output, token_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, rows)


def _verify_publication(
    connection: duckdb.DuckDBPyConnection, source_file_id: UUID, run_id: UUID,
    records: tuple[FinancialRecord, ...], issue_rows: tuple[tuple, ...],
) -> None:
    actual_charges = connection.execute("""
        SELECT source_file_id, run_id, logical_record_ordinal FROM stg.billing_charges
        WHERE source_file_id = ? OR run_id = ?
    """, [source_file_id, run_id]).fetchall()
    actual_issues = connection.execute("""
        SELECT run_id, source_file_id, logical_record_ordinal, field_name, rule_code,
               rule_version, severity, affected_output, token_state
        FROM stg.billing_issues WHERE source_file_id = ? OR run_id = ?
    """, [source_file_id, run_id]).fetchall()
    if (
        len(actual_charges) != len(records)
        or set(actual_charges) != {(source_file_id, run_id, record.ordinal) for record in records}
    ):
        raise FixtureIngestionError("transactional billing record lineage mismatch")
    if len(actual_issues) != len(issue_rows) or set(actual_issues) != set(issue_rows):
        raise FixtureIngestionError("transactional quality issue lineage mismatch")


def _publish(
    connection: duckdb.DuckDBPyConnection,
    sources: tuple[tuple[ManifestEntry, tuple[FinancialRecord, ...]], ...],
) -> tuple[PublishedSource, ...]:
    ledger = connection.execute("""
        SELECT version, migration_name, migration_sha256 FROM meta.schema_migrations
    """).fetchall()
    if ledger != [(_V1_VERSION, _V1_NAME, _v1_checksum())]:
        raise FixtureIngestionError("fixture database must have the accepted billing v1 migration")

    # The unique original-source identity protects publication across connections.
    # A matching locator does not establish byte equivalence.
    for entry, _ in sources:
        existing = connection.execute("""
            SELECT source_locator FROM meta.source_files
            WHERE source_namespace = ? AND original_file_sha256 = ?
        """, [entry.source_namespace, entry.original_file_sha256]).fetchone()
        if existing is not None:
            raise ReplayRefused(entry, locator_changed=existing[0] != entry.path)

    published = []
    for entry, records in sources:
        source_file_id = _register_source(connection, entry)
        run_id = _register_run(connection, source_file_id)
        _verify_lineage(connection, entry, source_file_id, run_id, records)
        issue_rows = _issue_rows(entry, source_file_id, run_id, records)
        _insert_charges(connection, source_file_id, run_id, records)
        _insert_issues(connection, issue_rows)
        _verify_publication(connection, source_file_id, run_id, records, issue_rows)
        finished = connection.execute("""
            UPDATE meta.ingestion_runs SET status = 'succeeded', finished_at = current_timestamp
            WHERE run_id = ? AND source_file_id = ? AND status = 'pending'
            RETURNING run_id
        """, [run_id, source_file_id]).fetchall()
        if finished != [(run_id,)]:
            raise FixtureIngestionError("fixture ingestion run could not be finalized")
        published.append(PublishedSource(entry, source_file_id, run_id, records, len(issue_rows)))
    return tuple(published)


def ingest_fixture(
    config: DatabaseConfig, landing: Path, scratch: Path, manifest: bytes, *,
    max_total_bytes: int = _MAX_FIXTURE_BYTES,
) -> tuple[PublishedSource, ...]:
    """Verify a bounded batch, then publish it in one transaction on a disposable v1 database."""
    _check_fixture_target(config, scratch)
    sources = _prepare(landing, scratch, parse_manifest(manifest), max_total_bytes)
    try:
        with connect_database(config) as connection:
            connection.execute("BEGIN TRANSACTION")
            try:
                published = _publish(connection, sources)
            except Exception as exc:
                try:
                    connection.execute("ROLLBACK")
                except duckdb.Error:
                    raise FixtureIngestionError("rollback failed; verify fixture database state before retrying") from None
                if isinstance(exc, duckdb.Error):
                    raise FixtureIngestionError("fixture database rejected the batch; transaction rolled back") from None
                raise
            try:
                connection.execute("COMMIT")
            except duckdb.Error:
                raise FixtureIngestionError("commit outcome is uncertain; verify fixture database state before retrying") from None
    except AnalyticsError:
        raise FixtureIngestionError("could not access the disposable fixture database") from None
    return published
