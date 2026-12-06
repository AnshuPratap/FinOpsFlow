"""Physical billing contract and explicit v1 DuckDB migration."""

from contextlib import closing
from hashlib import sha256

import duckdb

from .database import SCHEMAS, AnalyticsError, DatabaseConfig, connect_database

# (Exact reference source name, typed staging name, DuckDB type), in source order.
BILLING_FIELDS = (
    ("AvailabilityZone", "availability_zone", "VARCHAR"),
    ("BilledCost", "billed_cost", "DECIMAL(24,13)"),
    ("BillingAccountId", "billing_account_id", "VARCHAR"),
    ("BillingAccountName", "billing_account_name", "VARCHAR"),
    ("BillingCurrency", "billing_currency", "VARCHAR"),
    ("BillingPeriodEnd", "billing_period_end_local", "TIMESTAMP"),
    ("BillingPeriodStart", "billing_period_start_local", "TIMESTAMP"),
    ("ChargeCategory", "charge_category", "VARCHAR"),
    ("ChargeClass", "charge_class", "VARCHAR"),
    ("ChargeDescription", "charge_description", "VARCHAR"),
    ("ChargeFrequency", "charge_frequency", "VARCHAR"),
    ("ChargePeriodEnd", "charge_period_end_local", "TIMESTAMP"),
    ("ChargePeriodStart", "charge_period_start_local", "TIMESTAMP"),
    ("CommitmentDiscountCategory", "commitment_discount_category", "VARCHAR"),
    ("CommitmentDiscountId", "commitment_discount_id", "VARCHAR"),
    ("CommitmentDiscountName", "commitment_discount_name", "VARCHAR"),
    ("CommitmentDiscountStatus", "commitment_discount_status", "VARCHAR"),
    ("CommitmentDiscountType", "commitment_discount_type", "VARCHAR"),
    ("ConsumedQuantity", "consumed_quantity", "DECIMAL(35,17)"),
    ("ConsumedUnit", "consumed_unit", "VARCHAR"),
    ("ContractedCost", "contracted_cost", "DECIMAL(24,13)"),
    ("ContractedUnitPrice", "contracted_unit_price", "DECIMAL(18,12)"),
    ("EffectiveCost", "effective_cost", "DECIMAL(24,13)"),
    ("InvoiceIssuerName", "invoice_issuer_name", "VARCHAR"),
    ("ListCost", "list_cost", "DECIMAL(24,13)"),
    ("ListUnitPrice", "list_unit_price", "DECIMAL(26,19)"),
    ("PricingCategory", "pricing_category", "VARCHAR"),
    ("PricingQuantity", "pricing_quantity", "DECIMAL(24,13)"),
    ("PricingUnit", "pricing_unit", "VARCHAR"),
    ("ProviderName", "provider_name", "VARCHAR"),
    ("PublisherName", "publisher_name", "VARCHAR"),
    ("RegionId", "region_id", "VARCHAR"),
    ("RegionName", "region_name", "VARCHAR"),
    ("ResourceId", "resource_id", "VARCHAR"),
    ("ResourceName", "resource_name", "VARCHAR"),
    ("ResourceType", "resource_type", "VARCHAR"),
    ("ServiceCategory", "service_category", "VARCHAR"),
    ("Id", "source_id", "VARCHAR"),
    ("ServiceName", "service_name", "VARCHAR"),
    ("SkuId", "sku_id", "VARCHAR"),
    ("SkuPriceId", "sku_price_id", "VARCHAR"),
    ("SubAccountId", "sub_account_id", "VARCHAR"),
    ("SubAccountName", "sub_account_name", "VARCHAR"),
    ("Tags", "tags_json", "JSON"),
)
SAMPLE_ID_FIELD = "Id"
REFERENCE_SOURCE_FIELDS = tuple(source for source, _, _ in BILLING_FIELDS)
FOCUS_SOURCE_FIELDS = tuple(source for source in REFERENCE_SOURCE_FIELDS if source != SAMPLE_ID_FIELD)
MONETARY_ACCUMULATION_TYPE = "DECIMAL(38,13)"

_PERIOD_FIELDS = ("billing_period_start", "billing_period_end", "charge_period_start", "charge_period_end")
_BILLING_COLUMNS = ",\n        ".join(
    [f"{column} {kind}" for _, column, kind in BILLING_FIELDS]
    + [f"{period}_raw VARCHAR" for period in _PERIOD_FIELDS]
    + [f"{period}_utc TIMESTAMPTZ" for period in _PERIOD_FIELDS]
    + ["tags_raw VARCHAR"]
)

_LEDGER_DDL = """
CREATE TABLE meta.schema_migrations (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    migration_name VARCHAR NOT NULL,
    migration_sha256 VARCHAR NOT NULL CHECK (regexp_full_match(migration_sha256, '[0-9a-f]{64}')),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT current_timestamp
)
"""
# DuckDB cannot enforce foreign keys across schemas. Keep staging in stg.
# Future ingestion must verify each staging (source_file_id, run_id) against meta in its write transaction.
_V1_TABLES = {
    "meta.source_files": """
    CREATE TABLE meta.source_files (
        source_file_id UUID PRIMARY KEY,
        source_namespace VARCHAR NOT NULL CHECK (NOT regexp_full_match(source_namespace, '[[:space:]]*')),
        original_file_sha256 VARCHAR NOT NULL CHECK (regexp_full_match(original_file_sha256, '[0-9a-f]{64}')),
        source_locator VARCHAR NOT NULL CHECK (NOT regexp_full_match(source_locator, '[[:space:]]*')),
        source_schema_version VARCHAR NOT NULL CHECK (NOT regexp_full_match(source_schema_version, '[[:space:]]*')),
        source_timezone VARCHAR,
        timezone_evidence VARCHAR,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT current_timestamp,
        UNIQUE (source_namespace, original_file_sha256),
        CHECK (
            source_timezone IS NULL OR (
                NOT regexp_full_match(source_timezone, '[[:space:]]*')
                AND timezone_evidence IS NOT NULL
                AND NOT regexp_full_match(timezone_evidence, '[[:space:]]*')
            )
        )
    )
    """,
    "meta.ingestion_runs": """
    CREATE TABLE meta.ingestion_runs (
        run_id UUID PRIMARY KEY,
        source_file_id UUID NOT NULL REFERENCES meta.source_files(source_file_id),
        started_at TIMESTAMPTZ NOT NULL DEFAULT current_timestamp,
        finished_at TIMESTAMPTZ,
        status VARCHAR NOT NULL CHECK (status IN ('pending', 'succeeded', 'failed')),
        UNIQUE (source_file_id, run_id),
        CHECK (
            (status = 'pending' AND finished_at IS NULL) OR
            (status IN ('succeeded', 'failed') AND finished_at IS NOT NULL AND finished_at >= started_at)
        )
    )
    """,
    "stg.billing_charges": f"""
    CREATE TABLE stg.billing_charges (
        {_BILLING_COLUMNS},
        source_file_id UUID NOT NULL,
        logical_record_ordinal BIGINT NOT NULL CHECK (logical_record_ordinal > 0),
        run_id UUID NOT NULL,
        PRIMARY KEY (source_file_id, logical_record_ordinal)
    )
    """,
    "stg.billing_issues": """
    CREATE TABLE stg.billing_issues (
        run_id UUID NOT NULL,
        source_file_id UUID NOT NULL,
        logical_record_ordinal BIGINT NOT NULL CHECK (logical_record_ordinal > 0),
        field_name VARCHAR NOT NULL,
        rule_code VARCHAR NOT NULL,
        rule_version VARCHAR NOT NULL,
        severity VARCHAR NOT NULL,
        affected_output VARCHAR NOT NULL,
        token_state VARCHAR,
        PRIMARY KEY (run_id, logical_record_ordinal, field_name, rule_code, rule_version, affected_output)
    )
    """,
}
_LEDGER = "meta.schema_migrations"
_V1_NAME = "physical_billing_schema"
_V1_VERSION = 1


def _v1_checksum() -> str:
    # Encode the versioned DDL in execution order with platform-independent newlines.
    return sha256("\n".join(ddl.strip() for ddl in _V1_TABLES.values()).encode("utf-8")).hexdigest()


def _catalog_tables(connection: duckdb.DuckDBPyConnection) -> dict[str, tuple[str, str | None]]:
    rows = connection.execute("""
        SELECT schema_name, table_name, 'table', sql
        FROM duckdb_tables() WHERE database_name = current_database()
        UNION ALL
        SELECT schema_name, view_name, 'view', NULL
        FROM duckdb_views() WHERE database_name = current_database() AND NOT internal
    """).fetchall()
    return {f"{schema}.{name}": (kind, ddl) for schema, name, kind, ddl in rows}


def _reference_catalog() -> dict[str, tuple[str, str | None]]:
    # Let the running DuckDB version canonicalize types, checks and defaults for comparison.
    with closing(duckdb.connect(
        ":memory:",
        config={
            "threads": 1,
            "memory_limit": "256MB",
            "temp_directory": "",
            "autoinstall_known_extensions": False,
            "autoload_known_extensions": False,
        },
    )) as reference:
        reference.execute("CREATE SCHEMA meta")
        reference.execute("CREATE SCHEMA stg")
        reference.execute(_LEDGER_DDL)
        for ddl in _V1_TABLES.values():
            reference.execute(ddl)
        return _catalog_tables(reference)


def migrate_database(config: DatabaseConfig) -> bool:
    """Apply billing schema v1 to an initialized database. Return whether it was applied."""
    checksum = _v1_checksum()
    with connect_database(config) as connection:
        try:
            connection.execute("BEGIN TRANSACTION")
            applied = _apply_v1(connection, checksum)
            connection.execute("COMMIT")
        except duckdb.Error as exc:
            # Closing this dedicated connection rolls back an incomplete transaction.
            raise AnalyticsError(f"Billing schema v1 migration failed for {config.path}: {exc}") from exc
    return applied


def _apply_v1(connection: duckdb.DuckDBPyConnection, checksum: str) -> bool:
    schemas = connection.execute("""
        SELECT schema_name FROM duckdb_schemas() WHERE database_name = current_database()
    """).fetchall()
    missing = set(SCHEMAS).difference(name for (name,) in schemas)
    if missing:
        raise AnalyticsError(f"Missing foundation schemas ({', '.join(sorted(missing))}). Run init first.")

    actual = _catalog_tables(connection)
    if _LEDGER in actual:
        expected = _reference_catalog()
        if actual[_LEDGER] != expected[_LEDGER]:
            raise AnalyticsError(f"Incompatible migration ledger {_LEDGER}.")
        # Standalone unique indexes change accepted rows without changing the catalog's table DDL.
        unique_indexes = connection.execute("""
            SELECT schema_name || '.' || table_name, index_name
            FROM duckdb_indexes()
            WHERE database_name = current_database() AND is_unique
            ORDER BY schema_name, table_name, index_name
        """).fetchall()
        for table, index in unique_indexes:
            if table == _LEDGER or table in _V1_TABLES:
                raise AnalyticsError(f"Unexpected unique index {index} on managed billing table {table}.")
        records = connection.execute(
            "SELECT version, migration_name, migration_sha256 FROM meta.schema_migrations ORDER BY version"
        ).fetchall()
        for version, name, recorded_checksum in records:
            if version != _V1_VERSION:
                raise AnalyticsError(f"Unsupported billing schema migration version {version}.")
            if (name, recorded_checksum) != (_V1_NAME, checksum):
                raise AnalyticsError("Billing schema v1 migration name or checksum mismatch.")
        if records:
            for table in _V1_TABLES:
                if actual.get(table) != expected[table]:
                    raise AnalyticsError(f"Incompatible or missing v1 billing table {table}.")
            return False

    conflicts = _V1_TABLES.keys() & actual.keys()
    if conflicts:
        raise AnalyticsError(f"Unversioned billing objects require reconciliation: {', '.join(sorted(conflicts))}.")
    if _LEDGER not in actual:
        connection.execute(_LEDGER_DDL)
    for ddl in _V1_TABLES.values():
        connection.execute(ddl)
    connection.execute(
        "INSERT INTO meta.schema_migrations (version, migration_name, migration_sha256) VALUES (?, ?, ?)",
        [_V1_VERSION, _V1_NAME, checksum],
    )
    return True
