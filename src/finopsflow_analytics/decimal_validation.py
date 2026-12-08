"""Exact financial validation for provisional billing Parquet fixtures."""

from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from decimal import Context, Decimal, Inexact, InvalidOperation
from pathlib import Path
import re

import duckdb

from .billing_schema import BILLING_FIELDS
from .manifest_validation import ManifestEntry
from .parquet_validation import (
    ParquetValidationError, ValidatedParquet, _ORDINAL, _SCAN, _staged_reader, validated_parquet,
)

_ABSOLUTE = r"[0-9]+(?:\.[0-9]+)?"
_FIXED = re.compile(rf"[+-]?{_ABSOLUTE}")
_SCIENTIFIC = re.compile(rf"[+-]?{_ABSOLUTE}[eE][+-]?[0-9]+")
_NON_FINITE = re.compile(r"[+-]?(?:inf(?:inity)?|s?nan[0-9]*)", re.ASCII | re.IGNORECASE)
_MAX_TOKEN_CHARS = 256
_READ_ROWS = 128
_RULE = "exact_decimal_v1"
_DECIMAL_TYPES = {
    source: tuple(map(int, sql_type.removeprefix("DECIMAL(").removesuffix(")").split(",")))
    for source, _, sql_type in BILLING_FIELDS
    if sql_type.startswith("DECIMAL(")
}
_RAW_TEXT_FIELDS = tuple(source for source, _, sql_type in BILLING_FIELDS if sql_type in ("TIMESTAMP", "JSON"))
_TEXT_FIELDS = tuple(source for source, _, _ in BILLING_FIELDS if source not in _DECIMAL_TYPES)


@dataclass(frozen=True, slots=True)
class DecimalResult:
    source_field: str
    classification: str | None = None
    value: Decimal | None = field(default=None, repr=False)
    raw_token: str | None = field(default=None, repr=False)
    typed_value: Decimal | int | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class FinancialIssue:
    source: ManifestEntry
    ordinal: int
    result: DecimalResult
    rule: str = _RULE


@dataclass(frozen=True, slots=True)
class FinancialRecord:
    source: ManifestEntry
    ordinal: int
    fields: tuple[DecimalResult, ...]
    source_text: tuple[tuple[str, str | None], ...] = field(repr=False)

    @property
    def raw_timestamps_and_tags(self) -> tuple[tuple[str, str | None], ...]:
        return tuple((name, value) for name, value in self.source_text if name in _RAW_TEXT_FIELDS)

    @property
    def issues(self) -> tuple[FinancialIssue, ...]:
        return tuple(
            FinancialIssue(self.source, self.ordinal, result)
            for result in self.fields
            if result.classification is not None
        )


def _text_issue(token: str) -> str | None:
    if len(token) > _MAX_TOKEN_CHARS:
        return "token_too_long"
    if not token:
        return "empty_string"
    if token.isspace():
        return "whitespace_only"
    if token == "NULL":
        return "literal_null_upper"
    if token == "null":
        return "literal_null_lower"
    if _FIXED.fullmatch(token):
        return None
    if _NON_FINITE.fullmatch(token):
        return "non_finite"
    if _SCIENTIFIC.fullmatch(token):
        return "unsupported_scientific_notation"
    return "invalid_numeric_text"


def _fixed_point(number: Decimal, precision: int, scale: int) -> tuple[Decimal | None, str | None]:
    if not number.is_finite():
        return None, "non_finite"
    if number.is_zero():
        return Decimal((int(number.is_signed()), (0,), -scale)), None
    if number.adjusted() >= precision - scale:
        return None, "overflow"

    # The local context bounds the result, and the trap prevents returning a
    # rounded value. Discarding trailing zeros can be exact and is permitted.
    context = Context(prec=precision, traps=[Inexact, InvalidOperation])
    quantum = Decimal((0, (1,), -scale))
    try:
        return number.quantize(quantum, context=context), None
    except (Inexact, InvalidOperation):
        return None, "excess_fractional_scale"


def validate_decimal(source_field: str, incoming: object) -> DecimalResult:
    """Classify original evidence and derive an exactly representable DECIMAL when possible."""
    if source_field not in _DECIMAL_TYPES:
        raise ValueError("source field is outside the billing decimal contract")
    precision, scale = _DECIMAL_TYPES[source_field]

    token = None
    typed = None
    if incoming is None:
        return DecimalResult(source_field, "sql_null")
    if type(incoming) is str:
        token = incoming
        issue = _text_issue(token)
        if issue is not None:
            return DecimalResult(source_field, issue, raw_token=token)
        number = Decimal(token)
    elif type(incoming) is Decimal:
        typed = incoming
        number = incoming
    elif type(incoming) is int:
        typed = incoming
        # Avoid converting an arbitrary-size integer to a decimal coefficient.
        if typed.bit_length() > 128:
            return DecimalResult(source_field, "overflow", typed_value=typed)
        number = Decimal(typed)
    elif isinstance(incoming, float):
        return DecimalResult(source_field, "floating_point")
    else:
        return DecimalResult(source_field, "unsupported_type")

    value, issue = _fixed_point(number, precision, scale)
    return DecimalResult(source_field, issue, value, token, typed)


def _financial_records(artifacts: tuple[ValidatedParquet, ...]) -> Iterator[FinancialRecord]:
    field_end = 1 + len(_DECIMAL_TYPES)
    for artifact in artifacts:
        try:
            present = dict(artifact.source_types)
            projection = ", ".join(
                f'"{name}"' if name == _ORDINAL or name in present else f'NULL::VARCHAR AS "{name}"'
                for name in (_ORDINAL, *_DECIMAL_TYPES, *_TEXT_FIELDS)
            )
            with _staged_reader(artifact.staged_path) as reader:
                # The file schema and source ordinals were validated by Phase 3C.
                reader.execute(f"SELECT {projection} FROM {_SCAN} ORDER BY {_ORDINAL}", [artifact.staged_path.as_posix()])
                while rows := reader.fetchmany(_READ_ROWS):
                    for row in rows:
                        results = tuple(validate_decimal(name, value) for name, value in zip(_DECIMAL_TYPES, row[1:field_end]))
                        text = tuple(zip(_TEXT_FIELDS, row[field_end:]))
                        yield FinancialRecord(artifact.entry, row[0], results, text)
        except duckdb.Error:
            raise ParquetValidationError(f"{artifact.entry.path}: could not read verified financial values") from None


@contextmanager
def validated_financial_records(
    root: Path, scratch_root: Path, entries: tuple[ManifestEntry, ...], *,
    max_total_bytes: int, min_free_bytes: int = 35 << 30,
) -> Iterator[Iterator[FinancialRecord]]:
    """Stream value results by manifest path, source ordinal and canonical field order."""
    with validated_parquet(
        root, scratch_root, entries, max_total_bytes=max_total_bytes, min_free_bytes=min_free_bytes,
    ) as artifacts, closing(_financial_records(artifacts)) as records:
        yield records
