# Unit Economics Input Requirements

Unit Economics consumes billing data provided by the owning engineering teams. The available fields and development direction below reflect the engineering response; details that are still open are marked as pending. Unit Economics does not own billing-data cleaning or normalization.

## Questions for the Data Engineer and Analytics Engineer

The following details still need confirmation before the module can connect to a shared dataset:

1. What will the final billing output table or dataset be called?
2. What are the finalized field definitions, data types, and level of detail for the available billing fields?
3. What source timezone applies to `ChargePeriodStart`, and what consistent reporting calendar should Unit Economics use? The sample dataset has no timezone offsets.
4. Where will the shared dataset live, and what access method and steps should the `unit-economics-ml` branch use?
5. Which telemetry source will provide the separate application and usage inputs, including App IDs, business-unit mappings, DAU, and API calls?

## Fields Unit Economics needs

### Confirmed available billing fields

The engineering response confirms that the billing data includes these fields. Their detailed definitions, types, and record grain still need to be documented by the data-owning team.

| Field | How Unit Economics will use it | Status / details to confirm |
|---|---|---|
| `EffectiveCost` | Primary cost measure for Unit Economics calculations | Available. Use as the primary measure for this module; confirm final definition, type, and grain. |
| `BilledCost` | Reconcile calculated costs with invoices | Available. Use for invoice reconciliation; do not assume it means the same thing as `EffectiveCost`. Confirm final definition, type, and grain. |
| `BillingCurrency` | Keep amounts associated with their currency | Available. Aggregate costs separately by currency; do not combine currencies without an agreed conversion method. Confirm type and meaning. |
| `ChargePeriodStart` | Source date field for assigning costs to a reporting period | Available. Derive `UsageDate` from this field. The source timezone and reporting calendar remain pending. |
| `ServiceName` | Group or report costs by service | Available. Confirm final definition, type, and grain. |
| `ResourceId` | Identify the resource associated with a cost | Available. Confirm final definition, type, and grain. |

`UsageDate` is a derived field, not one of the confirmed source fields listed above. Its derivation uses `ChargePeriodStart`; the timezone and consistent reporting calendar must be confirmed before date-based reporting is finalized.

### Proposed development direction

These are the current proposals for development and testing, not finalized dataset or access specifications:

- Use normalized Parquet as the proposed data-exchange format.
- Provide analytical outputs through DuckDB views.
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

- The engineering teams need to finalize the dataset/table name, field definitions and data types, record grain, date interpretation, and reporting calendar.
- A teammate can access both the `analytics-engineering` and `unit-economics-ml` branches. The shared dataset location and access method are not finalized, so branch access alone does not establish how the module will read the data.
- The proposed Parquet exchange, DuckDB views, and initial CSV testing approach need confirmation before they are treated as the finalized interface.
- The separate application and usage inputs, and their telemetry source, need to be identified and made available.
- Unit Economics consumes the billing data it receives. It does not clean or normalize that data. If fields are missing or data needs correction, the issue must be raised with the team that owns the data.

## Status and next actions

- **Available:** The six billing fields listed above, as reported by engineering.
- **Working direction:** `EffectiveCost` for Unit Economics, `BilledCost` for invoice reconciliation, currency-separated aggregation, and `UsageDate` derived from `ChargePeriodStart`.
- **Pending:** Final dataset name and field specifications; timezone and reporting calendar; shared dataset location and access procedure; confirmation of the proposed exchange and output formats; and telemetry source and availability for separate inputs.
- **Next:** Data Engineering and Analytics Engineering should confirm the pending items and publish the shared dataset and access details. Once the source and interface are available, the `unit-economics-ml` branch can integrate the billing data and separately supplied application and usage inputs.