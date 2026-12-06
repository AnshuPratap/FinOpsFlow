# FinOpsFlow

**FinOpsFlow is a planned cloud cost intelligence and unit economics project.** It aims to bring cloud billing data and application usage data together so teams can understand cloud spend, allocate costs, calculate usage-based metrics, and investigate unusual cost changes.

> **Project status:** This repository documentation describes the intended scope and design. It does not claim that integrations, datasets, models, anomaly detection, or dashboards are already implemented.

## Problem

Cloud bills show what was charged, while application telemetry shows how services are used. Connecting these views can help teams understand how cloud costs relate to activity such as daily active users (DAU) and API calls.

FinOpsFlow is intended to create a common workflow for processing billing data from AWS and Azure, preparing it for analysis, calculating agreed unit cost metrics, and presenting the results.

## Objectives

- Ingest AWS Cost and Usage Report (CUR) and Azure billing data.
- Normalize supported billing fields to a FOCUS 1.0-aligned schema.
- Use Parquet for standardized data exchange or storage.
- Prepare analytical cost and usage models with dbt and a selected query engine.
- Combine allocated cloud cost with telemetry such as DAU and API calls.
- Define and report unit metrics such as cost per active user and cost per API call.
- Identify unusual cost movements for review.
- Present agreed results through a dashboard.

## Planned workflow

```text
AWS CUR + Azure billing
          |
          v
  Ingestion and validation
          |
          v
 FOCUS 1.0-aligned data
          |
          v
   Parquet files
          |
          v
DuckDB and/or ClickHouse
          |
          v
      dbt models
          |
          +---- Billing costs + usage telemetry (DAU, API calls)
                              |
                              v
       Cost allocation, unit economics, anomaly analysis
                              |
                              v
                  Superset and/or React dashboard
```

This is the proposed workflow. Tool choices and integrations still need team confirmation.

## Project modules

| Module | Planned responsibility |
|---|---|
| Data Engineering | Ingest AWS and Azure billing data, validate records, map supported fields to FOCUS 1.0, and prepare Parquet output |
| Database & Analytics Engineering | Query or load standardized data and build reusable analytical models with dbt |
| Unit Economics & ML | Define cost allocation and unit metric rules, use telemetry, and develop anomaly analysis |
| Dashboard Development | Present agreed cost, usage, unit metric, and anomaly information |

Module ownership and detailed interfaces should be agreed by the team.

## Planned technology

| Area | Planned technology or standard | Status |
|---|---|---|
| Billing inputs | AWS CUR and Azure billing data | Requirements identified; formats and access pending |
| Normalization | FOCUS 1.0 | Target identified; supported fields to be agreed |
| Data format | Parquet | Planned |
| Analytical engine | DuckDB and/or ClickHouse | Selection pending |
| Transformations | dbt | Planned; adapter and runtime pending |
| Dashboard | Superset and/or React | Selection and integration approach pending |

## Documentation

- **Data schema** — `documentation/data_schema.md` .It should define fields, types, descriptions, and required/optional status.

## Milestones

The project is planned over four weeks. The detailed outcomes below are a proposed sequence for team review:

1. **Week 1 — Define and inspect:** Review source fields, draft the shared schema, identify telemetry inputs, and record metric questions.
2. **Week 2 — Ingest and standardize:** Develop a sample ingestion path, validate mappings, and produce standardized Parquet.
3. **Week 3 — Model and analyze:** Build analytical models, define allocation and unit metrics, and prototype anomaly analysis.
4. **Week 4 — Integrate and present:** Connect the dashboard, review the end-to-end workflow, and finalize documentation.

## Data, testing, and limitations

Availability of live AWS, Azure, and telemetry data has not been confirmed. Development may use approved representative or synthetic data, labeled accordingly. FOCUS 1.0 coverage, allocation rules, metric formulas, anomaly methods, and technology selections require team agreement.

Planned validation includes checking source fields and types, documenting unmapped fields, comparing normalized totals with source totals for a sample, verifying Parquet output, testing metric edge cases, and tracing dashboard values back to analytical outputs. Results should be documented only after the checks are actually performed.

An anomaly result is an investigation signal; it does not by itself prove a billing error or identify its cause.

## Analytics database foundation

The analytics module provides a local DuckDB connection and an explicit, repeatable schema bootstrap. It creates five empty schemas: `meta` for metadata, `raw` for landing, `stg` for validation, `int` for intermediate models, and `mart` for analytical outputs. Billing ingestion, reconciliation, dbt models, and downstream interfaces are future work.

### Setup

Run from the repository root. The verified environment uses 64-bit CPython 3.14.7, DuckDB 2.0.1, and pytest 9.2.0. Use the existing project venv if it is ready. For a fresh Windows x64 environment, the lock file pins direct and resolved test dependencies:

```powershell
New-Item -ItemType Directory -Force .local/install/tmp, .local/install/cache | Out-Null
$env:TEMP = Join-Path $PWD '.local/install/tmp'
$env:TMP = $env:TEMP
py -3.14 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: --cache-dir .local/install/cache -r requirements-analytics.txt
& .\.venv\Scripts\python.exe -m pip check
```

The temporary environment variables apply to that PowerShell session. The analytics Python range in `pyproject.toml` applies to this module.

### Initialize and test

```powershell
$env:PYTHONPATH = Join-Path $PWD 'src'
& .\.venv\Scripts\python.exe -m finopsflow_analytics init
& .\.venv\Scripts\python.exe -m pytest --basetemp .local/analytics/pytest -p no:cacheprovider
```

`init` creates `.local/analytics/finopsflow.duckdb` when necessary and adds missing schemas in one transaction. It preserves existing tables and rows. Run one writer process at a time. Opening a normal connection requires an existing database, and importing the module performs no initialization. Tests use disposable databases and fixtures. Pytest clears the dedicated `--basetemp` directory on each run.

The defaults in `config/analytics.toml` use one thread, a `256MB` buffer memory limit, a `2GB` temporary-storage cap, and `.local/analytics/tmp` for spills. DuckDB's buffer limit does not cap process-wide memory. Use `init --config config/analytics.local.toml` to select a complete local TOML override, including a separate DB and temporary path for experiments. Relative config and data paths resolve from the working directory, so run from the repository root. Runtime files, local override config, and the virtual environment are Git-ignored.

The small fixtures do not verify spill performance. Previous smoke tests verified representative exact decimal storage and aggregation, and decimal division returned `DOUBLE`. Explicit-offset `TIMESTAMPTZ` worked in fixtures. Source timezone remains unknown, and named-zone handling needs separate ICU verification. Extension autoload and auto-install are disabled in the foundation connections.

### Physical billing schema

Use a complete local TOML override with a disposable database path such as `.local/analytics/billing-fixture.duckdb` and a separate spill directory. With the environment above:

```powershell
& .\.venv\Scripts\python.exe -m finopsflow_analytics init --config config/analytics.local.toml
& .\.venv\Scripts\python.exe -m finopsflow_analytics migrate --config config/analytics.local.toml
```

The explicit `migrate` command requires an existing database with the five foundation schemas and an explicit configuration. Version 1 creates the billing tables and writes the version, migration name, DDL checksum and application instant to `meta.schema_migrations` in one transaction. Repeating the command verifies the ledger, table definitions and absence of unexpected standalone unique indexes on managed tables. It reports incompatible tables, unversioned name collisions, or an unexpected version or checksum and preserves existing data. Keep writes serial and use a disposable copy for acceptance testing.

| Relation | Purpose |
|---|---|
| `meta.schema_migrations` | Tracks the applied physical schema version and migration checksum. |
| `meta.source_files` | Stores source namespace, original SHA-256, portable source locator, source schema version and optional timezone provenance with evidence. |
| `meta.ingestion_runs` | Records attempts against registered files and checks status and finish timestamps. |
| `stg.billing_charges` | Stores typed billing candidates with original time and tags text and source-file, record-ordinal and run keys. |
| `stg.billing_issues` | Stores per-run, per-record findings with field or record scope, rule and version, severity, affected output and optional token state. Issues can point to a source record absent from the typed candidate table. |

`BILLING_FIELDS` explicitly maps the ordered 44-field reference shape to typed columns. It includes 43 standard FOCUS fields and the nullable sample-only `Id` as `source_id`. Lineage and provenance sit outside the source projection. File identity is unique within `(source_namespace, original_file_sha256)`, and charge rows use a positive logical record ordinal per registered file. Count logical data records before filtering and exclude the header. DuckDB 2.0.1 enforces the run-to-file foreign key inside `meta`. It disallows foreign keys across schemas. Before publication, the future writer must verify in the same transaction that every staging charge and issue references a registered source file and a run belonging to that file. Writer acceptance must cover unknown files, unknown runs, mismatched file/run pairs, orphan charges and invalid issue lineage. Replay execution and cross-export deduplication are future work.

| Source values | Physical type |
|---|---|
| BilledCost, EffectiveCost, ListCost, ContractedCost, PricingQuantity | `DECIMAL(24,13)` |
| ContractedUnitPrice | `DECIMAL(18,12)` |
| ListUnitPrice | `DECIMAL(26,19)` |
| ConsumedQuantity | `DECIMAL(35,17)` |

Preserve signed amounts and legitimate zeros. At ingestion, parse the original token as an exact decimal, check that the scale fits after disregarding insignificant trailing zeros, and check the absolute value against the declared range before casting. A DuckDB decimal cast can round excess scale. Keep the original token or its immutable source reference and record an issue when the value cannot be represented exactly. Keep billed and effective amounts separate. Qualify monetary sums by verified billing currency and use `DECIMAL(38,13)`, with a separate disposition for missing or invalid currency.

Period boundaries have nullable original text, parsed source wall times (`TIMESTAMP`), and verified instants (`TIMESTAMPTZ`). Use explicit verified offsets or agreed source-zone provenance to populate instants. Keep unresolved instants null and retain half-open period semantics `[start, end)`. Reporting dates depend on a separately agreed calendar. For offset-independent inspection with the pinned Windows fixture environment, query instants as epoch microseconds in SQL when Python cannot materialize the session’s named timezone.

All source fields in the candidate table are nullable. `tags_raw` preserves text such as literal `NULL`, an empty string, malformed JSON, or a JSON scalar. `tags_json` is intended for verified objects. The ingestion boundary must validate object shape and duplicate keys before casting, preserve quote-aware source token state, and record exceptions without dropping source evidence. Exact null mappings and eligibility rules remain open.

The provisional `raw.v_focus_charges` interface projects the ordered source names from external Parquet files selected by an explicit manifest. Fixtures show that an absent standard field fails binding, the optional sample Id can be projected as a typed null, and an unexpected field stays outside the explicit projection. Projection alone preserves an incompatible physical type, so the future ingestion boundary must inspect field types before casting. These checks use synthetic Parquet with separate ordinal metadata. The migration creates no persisted landing view, copied dataset, or ingestion pipeline. Producer format, manifest and token lineage await agreement.
