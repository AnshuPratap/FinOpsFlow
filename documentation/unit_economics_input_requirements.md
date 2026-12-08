# Unit Economics Input Requirements

Unit Economics consumes billing data prepared by the owning engineering teams. Data Engineering’s converter writes a 44-column Parquet file to `data/processed/focus_data_raw.parquet` by default. The converter reads source columns as strings. Generated Parquet files and `data/processed/` are excluded from Git, so the file must be available locally or through an agreed shared location. Analytics Engineering defines a typed `stg.billing_charges` table, but its current README says billing ingestion is future work. The Parquet output is therefore not yet a populated shared Analytics table. Unit Economics does not own billing-data cleaning or normalization.

## Questions for the Data Engineer and Analytics Engineer

The following details still need confirmation before the module can connect to a shared dataset:

1. How will the Data Engineering Parquet output be loaded into and made accessible through `stg.billing_charges`?
2. Will Analytics preserve the source-to-staging field mappings and apply the typed staging definitions when it loads the Parquet file?
3. What timezone evidence applies to `ChargePeriodStart`, and what consistent reporting calendar should Unit Economics use?
4. Where will the shared dataset live, and what access method and steps should the `unit-economics-ml` branch use?
5. Which telemetry source will provide the separate application and usage inputs, including App IDs, business-unit mappings, DAU, and API calls?

## Fields Unit Economics needs

### Billing fields in the Data Engineering source

The Data Engineering source contains these source fields. The Parquet converter preserves them as strings; the Analytics staging names and types below are defined for the future load into `stg.billing_charges`.

| Data Engineering source field | Unit Economics use | Analytics staging field in `stg.billing_charges` |
|---|---|---|
| `EffectiveCost` | Proposed primary cost measure | `effective_cost` — `DECIMAL(24,13)` |
| `BilledCost` | Invoice reconciliation | `billed_cost` — `DECIMAL(24,13)` |
| `BillingCurrency` | Keep amounts separate by currency | `billing_currency` — `VARCHAR` |
| `ChargePeriodStart` | Source for the reporting date | `charge_period_start_local` — `TIMESTAMP`; raw and UTC companion fields are also defined |
| `ServiceName` | Service-level grouping | `service_name` — `VARCHAR` |
| `ResourceId` | Resource identification and possible allocation mapping | `resource_id` — `VARCHAR` |

`UsageDate` is not a source billing column. Derive it from the approved interpretation of `charge_period_start_local` or `charge_period_start_utc` only after the reporting timezone and calendar are set. The raw source value is retained for traceability.

### Proposed development direction

These are the current proposals for development and testing, not finalized dataset or access specifications:

- Use Data Engineering’s Parquet output as the billing exchange file.
- Load it into the typed `stg.billing_charges` table before treating it as an Analytics input; this ingestion step is not implemented yet.
- Use CSV for initial testing.
- Use `EffectiveCost` for Unit Economics and `BilledCost` for invoice reconciliation.
- Aggregate cost amounts separately by `BillingCurrency`.
- Derive `UsageDate` from `ChargePeriodStart`, subject to confirmation of the source timezone and reporting calendar.

### Separate inputs required

Billing data alone does not provide all inputs needed for Unit Economics. These require separate inputs:

- Application IDs (App IDs)
- Business-unit mappings
- Daily active users (DAU)
- API calls

The telemetry source for these inputs has not yet been confirmed.

## What this module depends on

- Analytics Engineering needs to implement and document loading the Parquet file into `stg.billing_charges` and provide an access method for Unit Economics.
- The generated Parquet file is ignored by Git; sharing a branch does not share the dataset itself.
- Confirm the reporting timezone and calendar before deriving `UsageDate` from the local or UTC timestamp field.
- The separate application and usage inputs, and their telemetry source, need to be identified and made available.
- Unit Economics consumes the billing data it receives. It does not clean or normalize that data. If fields are missing or data needs correction, the issue must be raised with the team that owns the data.

## Status and next actions

- **Prepared by Data Engineering:** A converter that writes 44 source columns to Parquet at `data/processed/focus_data_raw.parquet` by default; it reads the columns as strings.
- **Defined by Analytics Engineering:** Typed source-to-staging mappings and the `stg.billing_charges` table structure.
- **Not connected yet:** The Parquet-to-DuckDB billing load and shared access for Unit Economics.
- **Separate input:** The telemetry sample remains illustrative; a real telemetry source and the application mapping are still needed.
- **Next:** Have Analytics Engineering load the Parquet file into `stg.billing_charges` and share the access details. Then join its billing records to separately provided telemetry and approved application allocation mappings.
