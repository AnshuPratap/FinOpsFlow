# Unit Economics Input Requirements

Before we build the Unit Economics calculations, we need to know what billing data will be available and how our branch can access it. These details are still waiting on confirmation from Data Engineering and Database & Analytics Engineering.

## Questions for the Data Engineer and Analytics Engineer

1. What will the final billing output table be called?
2. Will it include `EffectiveCost`, `BilledCost`, or both? Which cost field should Unit Economics use?
3. Will it include `ResourceId`, `ServiceName`, `UsageDate` (or charge date), and `BillingCurrency`? Please confirm what each field means, its data type, and its level of detail.
4. Will the data be available in DuckDB or as Parquet files?
5. How will our `unit-economics-ml` branch access the data? Please share the agreed connection or file location and any access steps.

## Fields Unit Economics needs

| Field | How Unit Economics will use it | What we need to confirm |
|---|---|---|
| `EffectiveCost` and/or `BilledCost` | Provide the cost amount for calculations | Which fields are available and which one to use. These measures should not be assumed to mean the same thing. |
| `ResourceId` | Identify the resource associated with a cost | Whether it is available and how it is defined. |
| `ServiceName` | Group or report costs by service | Whether it is available and how it is defined. |
| `UsageDate` / charge date | Put costs into the right reporting period | What date it represents, the data's time grain, and its timezone. |
| `BillingCurrency` | Keep cost amounts tied to their currency | Whether it is available. Keep currencies separate unless the team agrees on a conversion method. |

## What this module depends on

- The teams need to confirm the table name and fields, the cost measure to use, date details, storage format, and branch access.
- We need access to the agreed data source before building calculations against it. Table names, schemas, paths, and connection details are not known yet.
- Unit Economics uses the billing data it receives. It does not clean or normalize that data. If fields are missing or the data needs correction, we will raise that with the team that owns it.