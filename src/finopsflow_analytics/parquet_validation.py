"""Validate provisional billing Parquet inside the verified staging lifetime."""

from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

import duckdb

from .billing_schema import BILLING_FIELDS, FOCUS_SOURCE_FIELDS
from .manifest_validation import ManifestEntry, VerifiedArtifact, verified_artifacts

_ORDINAL = "logical_csv_record_ordinal"
_PROVENANCE = ("source_namespace", "original_file_sha256")
_SOURCE_TYPES = {
    source: (kind, "VARCHAR") if kind.startswith("DECIMAL(") else ("VARCHAR",)
    for source, _, kind in BILLING_FIELDS
}
_CONTRACT_TYPES = _SOURCE_TYPES | {_ORDINAL: ("BIGINT",)} | {
    field: ("VARCHAR",) for field in _PROVENANCE
}
_MAX_FOOTER_BYTES = 1 << 20
_MAX_ROW_GROUPS = 128
_MAX_ROWS = 100_000
_MAX_BATCH_ROWS = 250_000
_MAX_DECODED_BYTES = 256 << 20
_SPILL_BYTES = 2_000_000_000  # DuckDB's 2GB setting, in bytes.
_SCAN = "read_parquet(?, hive_partitioning = false)"


class ParquetValidationError(ValueError):
    """A staged artifact violates the provisional Parquet input contract."""


@dataclass(frozen=True, slots=True)
class ValidatedParquet:
    entry: ManifestEntry
    staged_path: Path
    row_count: int
    source_types: tuple[tuple[str, str], ...]
    lineage_fields: tuple[str, ...]
    decoded_bytes: int


def _footer_size(artifact: VerifiedArtifact) -> int:
    size = artifact.entry.size_bytes
    if size < 12:
        raise ParquetValidationError("empty or truncated Parquet artifact")
    with artifact.staged_path.open("rb") as file:
        header = file.read(4)
        file.seek(-8, 2)
        trailer = file.read(8)
    if header != b"PAR1" or trailer[4:] != b"PAR1":
        raise ParquetValidationError("invalid or unsupported Parquet signature")
    length = int.from_bytes(trailer[:4], "little")
    if not 1 <= length <= min(size - 12, _MAX_FOOTER_BYTES):
        raise ParquetValidationError("invalid Parquet footer length or footer limit exceeded")
    return length


def _schema(connection: duckdb.DuckDBPyConnection, path: str) -> dict[str, str]:
    # Inspect footer names before DuckDB can disambiguate them in a SELECT.
    rows = connection.execute("""
        SELECT name, num_children, repetition_type, duckdb_type
        FROM parquet_schema(?) ORDER BY column_id LIMIT ?
    """, [path, len(_CONTRACT_TYPES) + 2]).fetchall()
    if not 2 <= len(rows) <= len(_CONTRACT_TYPES) + 1:
        raise ParquetValidationError("invalid Parquet schema width or width limit exceeded")
    if rows[0][1] != len(rows) - 1 or any(
        not name or children not in (None, 0) or repetition not in ("REQUIRED", "OPTIONAL") or kind is None
        for name, children, repetition, kind in rows[1:]
    ):
        raise ParquetValidationError("only flat, non-repeated Parquet columns are accepted")
    columns = {name: kind for name, _, _, kind in rows[1:]}
    if len({name.casefold() for name, *_ in rows[1:]}) != len(rows) - 1:
        raise ParquetValidationError("duplicate or case-ambiguous Parquet columns")

    missing = [name for name in (*FOCUS_SOURCE_FIELDS, _ORDINAL) if name not in columns]
    if missing:
        raise ParquetValidationError(f"missing required column {missing[0]} (exact spelling required)")
    if columns.keys() - _CONTRACT_TYPES.keys():
        raise ParquetValidationError("unexpected Parquet columns")
    for name, kind in columns.items():
        if kind not in _CONTRACT_TYPES[name]:
            raise ParquetValidationError(f"incompatible Parquet type for {name}")

    reader = connection.execute(f"DESCRIBE SELECT * FROM {_SCAN}", [path]).fetchall()
    if [(name, kind) for name, kind, *_ in reader] != list(columns.items()):
        raise ParquetValidationError("Parquet reader schema differs from footer schema")
    return columns


def _verify_groups(
    connection: duckdb.DuckDBPyConnection, path: str, data_end: int,
    width: int, row_count: int, row_groups: int,
) -> int:
    # Reject impossible chunk spans and over-budget decoded data before scanning values.
    groups, rows, decoded, valid = connection.execute("""
        SELECT count(*), coalesce(sum(group_rows), 0), coalesce(sum(decoded_bytes), 0),
               coalesce(bool_and(valid_group), true)
        FROM (
            SELECT max(row_group_num_rows) AS group_rows, sum(total_uncompressed_size) AS decoded_bytes,
                   count(*) = ? AND count(DISTINCT column_id) = ?
                   AND bool_and(coalesce(
                       row_group_num_columns = ? AND row_group_num_rows >= 0
                       AND num_values = row_group_num_rows AND total_uncompressed_size >= 0
                       AND total_compressed_size > 0 AND data_page_offset >= 4
                       AND data_page_offset < ?
                       AND (dictionary_page_offset IS NULL OR dictionary_page_offset BETWEEN 4 AND data_page_offset)
                       AND least(dictionary_page_offset, data_page_offset)::HUGEINT
                           + total_compressed_size <= ?, false
                   )) AS valid_group
            FROM parquet_metadata(?) GROUP BY row_group_id
        )
    """, [width, width, width, data_end, data_end, path]).fetchone()
    if not valid or groups != row_groups or rows != row_count:
        raise ParquetValidationError("inconsistent Parquet row groups or chunk metadata")
    if decoded > _MAX_DECODED_BYTES:
        raise ParquetValidationError("Parquet decoded byte budget exceeded")
    return decoded


def _verify_rows(
    connection: duckdb.DuckDBPyConnection, path: str, artifact: VerifiedArtifact,
    row_count: int, supplied_provenance: tuple[str, ...],
) -> None:
    # Hash aggregates force a decode of every column without exporting source rows.
    # They are discarded. The staged SHA-256 is the digest for integrity.
    mismatches = "".join(
        f", count(*) FILTER (WHERE {field} IS DISTINCT FROM ?)" for field in supplied_provenance
    )
    parameters = [getattr(artifact.entry, field) for field in supplied_provenance]
    result = connection.execute(f"""
        SELECT count(*), count(*) FILTER (WHERE {_ORDINAL} IS NULL OR {_ORDINAL} <= 0),
               count(DISTINCT {_ORDINAL}) {mismatches}, bit_xor(hash(COLUMNS(*)))
        FROM {_SCAN}
    """, [*parameters, path]).fetchone()
    if result[0] != row_count:
        raise ParquetValidationError("Parquet scan row count differs from metadata")
    if result[1]:
        raise ParquetValidationError("logical record ordinal must be positive and non-null")
    if result[2] != row_count:
        raise ParquetValidationError("duplicate logical record ordinal in original source")
    for index, field in enumerate(supplied_provenance, 3):
        if result[index]:
            raise ParquetValidationError(f"row lineage conflicts with manifest {field}")


@contextmanager
def _staged_reader(staged_path: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open a reader for one staged artifact while its owning context is open."""
    with closing(duckdb.connect(config={
        "threads": 1,
        "memory_limit": "256MB",
        "max_temp_directory_size": "2GB",
        "temp_directory": (staged_path.parent / "duckdb-tmp").as_posix(),
        "autoinstall_known_extensions": False,
        "autoload_known_extensions": False,
        "enable_external_file_cache": False,
    })) as connection:
        connection.execute("SET allowed_paths = ?", [[staged_path.as_posix()]])
        connection.execute("SET enable_external_access = false")
        yield connection


def _validate(
    artifact: VerifiedArtifact, remaining_rows: int, remaining_decoded_bytes: int | None,
) -> ValidatedParquet:
    try:
        footer = _footer_size(artifact)
        path = artifact.staged_path.as_posix()
        with _staged_reader(artifact.staged_path) as connection:
            rows, groups, size, length = connection.execute("""
                SELECT num_rows, num_row_groups, file_size_bytes, footer_size
                FROM parquet_file_metadata(?)
            """, [path]).fetchone()
            if (size, length) != (artifact.entry.size_bytes, footer):
                raise ParquetValidationError("Parquet size or footer metadata disagrees with the verified file")
            if (
                rows is None or groups is None
                or not 0 <= rows <= min(_MAX_ROWS, remaining_rows)
                or not 0 <= groups <= _MAX_ROW_GROUPS
            ):
                raise ParquetValidationError("invalid Parquet row metadata or row limits exceeded")
            columns = _schema(connection, path)
            decoded = _verify_groups(connection, path, size - footer - 8, len(columns), rows, groups)
            if remaining_decoded_bytes is not None and decoded > remaining_decoded_bytes:
                raise ParquetValidationError("Parquet batch decoded byte budget exceeded")
            provenance = tuple(field for field in _PROVENANCE if field in columns)
            _verify_rows(connection, path, artifact, rows, provenance)
    except ParquetValidationError as exc:
        raise ParquetValidationError(f"{artifact.entry.path}: {exc}") from None
    except (duckdb.Error, OSError):
        # DuckDB diagnostics may contain an absolute path or raw billing values.
        raise ParquetValidationError(f"{artifact.entry.path}: unreadable Parquet or invalid metadata") from None

    source_types = tuple((name, columns[name]) for name in _SOURCE_TYPES if name in columns)
    return ValidatedParquet(artifact.entry, artifact.staged_path, rows, source_types, (_ORDINAL, *provenance), decoded)


@contextmanager
def validated_parquet(
    root: Path, scratch_root: Path, entries: tuple[ManifestEntry, ...], *,
    max_total_bytes: int, min_free_bytes: int = 35 << 30,
    max_rows: int | None = None, max_decoded_bytes: int | None = None,
) -> Iterator[tuple[ValidatedParquet, ...]]:
    """Expose the complete validated batch. Close readers before exiting this context."""
    if type(min_free_bytes) is not int or min_free_bytes < 0:
        raise ParquetValidationError("invalid scratch free-space reserve")
    for limit in (max_rows, max_decoded_bytes):
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ParquetValidationError("invalid Parquet batch budget")
    with verified_artifacts(
        root, scratch_root, entries, max_total_bytes=max_total_bytes, min_free_bytes=min_free_bytes + _SPILL_BYTES,
    ) as artifacts:
        validated = []
        remaining = _MAX_BATCH_ROWS if max_rows is None else min(max_rows, _MAX_BATCH_ROWS)
        remaining_decoded = max_decoded_bytes
        for artifact in artifacts:
            member = _validate(artifact, remaining, remaining_decoded)
            validated.append(member)
            remaining -= member.row_count
            if remaining_decoded is not None:
                remaining_decoded -= member.decoded_bytes
        yield tuple(validated)
