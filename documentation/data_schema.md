# FinOpsFlow Data Schema

> **Status:** Proposed shared schema refinement awaiting pull request review. Physical types and validation policies are provisional and require team review and runtime validation.

The table preserves the 44 raw billing columns, source order, and field meanings. Keep the source CSV and original field text available for replay and audit. Database types below describe the proposed curated layer. Ingestion metadata is kept separately from the source CSV contract.

The pinned [FOCUS 1.0 reference sample](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data/blob/adbdd17a132984d6e8583c149c236d2199c3f5bc/FOCUS-1.0/README.md) had 5,488,359 records, zero malformed CSV records, and a 44/44 exact header match. It includes all 43 standard FOCUS 1.0 columns and the custom source column `Id`. These are sample findings. Full FOCUS 1.0 conformance has not been established.

| Column Name | Source / Proposed Curated Type | Description |
|---|---|---|
| `AvailabilityZone` | String | Availability zone associated with the billed resource or usage. |
| `BilledCost` | Decimal → DuckDB `DECIMAL(24,13)`, ClickHouse `Decimal(24,13)` | Cost amount billed for the charge. |
| `BillingAccountId` | String | Identifier of the billing account. |
| `BillingAccountName` | String | Display name of the billing account. |
| `BillingCurrency` | String | Currency code used for the billed amount. |
| `BillingPeriodEnd` | Source timestamp text → curated UTC instant | End boundary of the billing period. |
| `BillingPeriodStart` | Source timestamp text → curated UTC instant | Start boundary of the billing period. |
| `ChargeCategory` | String | Category that classifies the charge. |
| `ChargeClass` | String | Classification of the charge within its category. |
| `ChargeDescription` | String | Description supplied for the charge. |
| `ChargeFrequency` | String | Frequency at which the charge is billed. |
| `ChargePeriodEnd` | Source timestamp text → curated UTC instant | End boundary of the period covered by the charge. |
| `ChargePeriodStart` | Source timestamp text → curated UTC instant | Start boundary of the period covered by the charge. |
| `CommitmentDiscountCategory` | String | Category of the associated commitment discount. |
| `CommitmentDiscountId` | String | Identifier of the commitment discount. |
| `CommitmentDiscountName` | String | Name of the commitment discount. |
| `CommitmentDiscountStatus` | String | Status of the commitment discount. |
| `CommitmentDiscountType` | String | Type of commitment discount. |
| `ConsumedQuantity` | Decimal → DuckDB `DECIMAL(35,17)`, ClickHouse `Decimal(35,17)` | Quantity of the resource or service consumed. |
| `ConsumedUnit` | String | Unit used to measure consumed quantity. |
| `ContractedCost` | Decimal → DuckDB `DECIMAL(24,13)`, ClickHouse `Decimal(24,13)` | Cost calculated using contracted pricing. |
| `ContractedUnitPrice` | Decimal → DuckDB `DECIMAL(18,12)`, ClickHouse `Decimal(18,12)` | Contracted price per pricing unit. |
| `EffectiveCost` | Decimal → DuckDB `DECIMAL(24,13)`, ClickHouse `Decimal(24,13)` | Effective cost attributed to the charge. |
| `InvoiceIssuerName` | String | Name of the entity issuing the invoice. |
| `ListCost` | Decimal → DuckDB `DECIMAL(24,13)`, ClickHouse `Decimal(24,13)` | Cost calculated using list pricing. |
| `ListUnitPrice` | Decimal → DuckDB `DECIMAL(26,19)`, ClickHouse `Decimal(26,19)` | List price per pricing unit. |
| `PricingCategory` | String | Category describing the applied pricing. |
| `PricingQuantity` | Decimal → DuckDB `DECIMAL(24,13)`, ClickHouse `Decimal(24,13)` | Quantity used to calculate the charge. |
| `PricingUnit` | String | Unit used for the pricing quantity or unit price. |
| `ProviderName` | String | Name of the cloud or service provider. |
| `PublisherName` | String | Name of the publisher associated with the service or SKU. |
| `RegionId` | String | Identifier of the region. |
| `RegionName` | String | Display name of the region. |
| `ResourceId` | String | Identifier of the billed resource. |
| `ResourceName` | String | Display name of the billed resource. |
| `ResourceType` | String | Type of the billed resource. |
| `ServiceCategory` | String | Category of the billed service. |
| `Id` | String | Source identifier for this record or charge. Uniqueness across exports is unverified. |
| `ServiceName` | String | Name of the billed service. |
| `SkuId` | String | Identifier of the SKU. |
| `SkuPriceId` | String | Identifier of the SKU price record. |
| `SubAccountId` | String | Identifier of the associated sub-account. |
| `SubAccountName` | String | Display name of the associated sub-account. |
| `Tags` | Source text → validated JSON object | Resource tags represented as key-value pairs. Preserve original text and JSON value types. |

## Decimals and financial arithmetic

Observed maxima are listed as precision / scale / integer digits. Individual maxima can come from different rows.

| Fields | Observed maxima |
|---|---:|
| `BilledCost`, `EffectiveCost`, `ListCost`, `ContractedCost` | 15 / 11 / 4 |
| `ContractedUnitPrice` | 14 / 11 / 3 |
| `ListUnitPrice` | 17 / 17 / 3 |
| `ConsumedQuantity` | 30 / 15 / 15 |
| `PricingQuantity` | 18 / 11 / 7 |

- Parse exact fixed-point values from source text. Check range and significant fractional digits before casting. Keep negative credits and adjustments, preserve original text, and flag values outside the proposed type. Aggregate quantities only across compatible units. Unit prices are rates.
- For monetary sums, widen inputs and verify a result of DuckDB `DECIMAL(38,13)` or ClickHouse `Decimal(38,13)`. Bound the sum using absolute amounts or group size times maximum absolute amount. Check intermediate widths for price × quantity and allocations. Validate result types and overflow behavior on the selected engine versions, especially ClickHouse Decimal128/256.
- DuckDB decimal division produces floating-point results. ClickHouse decimal division drops excess fractional digits. Agree on exact arithmetic for reconciled derived measures, an explicit scale and rounding rule, and a zero-denominator outcome. Preserve wider inputs in raw text and review the portable result contract if DuckDB's 38-digit limit is exceeded. [DuckDB decimal arithmetic](https://duckdb.org/docs/2.0/sql/data_types/numeric) · [ClickHouse decimal arithmetic](https://clickhouse.com/docs/reference/data-types/decimal)

## Timestamp and reporting periods

Preserve the source strings for `BillingPeriodStart`, `BillingPeriodEnd`, `ChargePeriodStart`, and `ChargePeriodEnd`. The sample values are offset-free `YYYY-MM-DD HH:MM:SS`. Timezone provenance must be verified per export before normalization to DuckDB `TIMESTAMPTZ` or ClickHouse `DateTime64(6, 'UTC')`. Retain unresolved values for currency reconciliation and flag them for time-based outputs. Validate precision and ambiguous or nonexistent local times when named zones apply. [FOCUS date/time format](https://focus.finops.org/docs/specification/v1-0/attributes/date-time-format/)

Use half-open periods `[start, end)`. Exclude unreadable or reversed intervals from time views and flag zero-length or unusually long cross-period intervals for review. The provisional calendar uses charge start for daily and monthly expenditure and billing-period boundaries for invoice reconciliation. The reporting timezone, point-charge exceptions, and any interval proration or residual rounding require team agreement.

## Validation and nullability

| Layer | Proposed handling |
|---|---|
| Raw | Keep the original file and tokens, including uppercase `NULL`, quoted empty strings, unquoted missing fields, and legitimate zeros. |
| Validated staging | Parse with quote-aware classification. Record typing, range, presence, and conditional rule results alongside the original token or its source reference. Apply source-specific null mappings only after approval. |
| Curated | Use typed values and applicable rules. Withhold invalid rows or affected metrics under the agreed severity policy. Preserve raw rows and maintain reversible quarantine. |

| Fields | Proposed checks and sample evidence |
|---|---|
| `BilledCost`, `EffectiveCost`, `BillingAccountId`, `ProviderName`, `ServiceName`, `ChargeCategory`, period boundaries | Require valid values in the applicable curated output. Preserve category spelling and flag unapproved variants, including 115 lowercase `usage` records in the sample. |
| `BillingCurrency`, `ServiceCategory` | Require valid values for the applicable curated output. The sample had 227 and 1,545 quoted empty strings, respectively. |
| `ChargeFrequency`, `ContractedCost`, `ListCost`, `InvoiceIssuerName`, `PublisherName` | FOCUS 1.0 disallows nulls when these fields are present. The sample had 115, 36,416, 259, 115, and 1,243 literal `NULL` tokens, respectively. Column presence for `ChargeFrequency` is recommended. |
| `ChargeClass`, `ConsumedQuantity`, `ConsumedUnit` | Require null charge class outside prior-period corrections. Check quantity on measured non-correction usage and verify the associated unit. Review 12,740 `Adjustment` rows with quantity separately from the lowercase `usage` rows. |
| Commitment discount fields | Check provider capability and field applicability. Require a null status if the discount ID is absent, and a status for applicable Usage with a discount ID. |
| Pricing fields and unit prices | Apply field-specific conditions and check quantity/unit consistency. The sample had 515 literal `NULL` tokens in each of `PricingQuantity` and `PricingUnit`, and 259 quoted empty `ListUnitPrice` values. |
| Account and resource dimensions, region, SKU, tags | Retain justified absences and validate provider-dependent fields. For example, require `ResourceId` when the provider assigns one. |

Report exceptions by source and rule with ingestion identity, field, rule version, severity, and affected outputs. Team review must resolve which exceptions block an entire curated row or only a metric. [FOCUS 1.0 column rules](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/tree/v1.0/specification/columns) · [FOCUS null handling](https://focus.finops.org/docs/specification/v1-0/attributes/null-handling/)

## Source identity and replay

All 5,488,359 sample `Id` values were unique within that file and matched their 1-based record ordinal. Keep `Id` as source metadata. The proposed ingestion identity is `(source_namespace, original_file_sha256, logical_csv_record_ordinal)`. Use an agreed feed or provider/account namespace and the original file checksum. Count logical data records before filtering and exclude the header from the ordinal.

Within a namespace, byte-identical replays reproduce the same keys. Recompression can change the checksum, and overlapping exports can contain the same charge under distinct ingestion keys. Validate business-key candidates across providers, accounts, periods, and exports before approving deduplication. The proposed identity adds no required CSV columns.

## Tags

The sample had 3,752,268 JSON objects, 1,736,090 literal `NULL` markers, and one unexpected JSON string. The sample's object members were strings. Preserve original key spelling, whitespace in keys, scalar value types, and JSON nulls. Validate object shape and detect duplicate keys before any parsing step can collapse them. Log exceptional values with a source reference.

| Layer | Proposed representation |
|---|---|
| Raw CSV | Original text and token state |
| Normalized Parquet | Raw UTF-8 text and nullable validated JSON text |
| DuckDB | Raw `VARCHAR` and validated `JSON` |
| ClickHouse | Raw `String` and validated `Nullable(String)` containing JSON text |

Tag extraction and business-unit mappings require team agreement. [FOCUS key-value format](https://focus.finops.org/docs/specification/v1-0/attributes/key-value-format/)

## Currency, provider and reconciliation

Group signed amounts by `BillingCurrency` and keep billed and effective measures separate. Validate ISO 4217 codes and report missing or invalid currency in separate quality buckets. Preserve provider source names for AWS, Google Cloud, Microsoft, and Oracle. Keep account and resource joins provider-aware while supporting common analytics across providers. Provider aliases and any FX conversion need separate approval. [FOCUS currency codes](https://focus.finops.org/docs/specification/v1-0/attributes/currency-code-format/)

| Pinned sample currency bucket | Rows | Exact raw `BilledCost` | Exact raw `EffectiveCost` |
|---|---:|---:|---:|
| USD | 5,488,132 | 103121.71404690744 | 74923.43740661209 |
| Missing | 227 | 0 | 0 |

USD was the sample's only populated currency. Use these sample-specific totals as exact regression references. Publish counts and cost totals by currency and measure for raw, curated, and excluded or quarantined records, plus signed transformation deltas and a separate count of unparseable amounts. For parseable amounts at the same currency grain, reconcile `raw = curated + excluded original amounts + (included original amounts - curated amounts)`. Preserve missing costs and format totals only at presentation.

## Downstream integration and review

| Module | Contract implications |
|---|---|
| Data Engineering | Preserve raw sources, provenance, replay identity, and validation evidence. Keep normalized output compatible with the 44-column source. |
| Database & Analytics Engineering | Verify physical types and arithmetic, implement agreed validation, and publish reconciled analytical outputs. |
| Unit Economics & Machine Learning | Consume currency-qualified costs and coordinate reporting grain, telemetry keys, allocation inputs, and zero-denominator handling. |
| Dashboard Development | Use agreed calendar, currency filters, billed/effective definitions, data-quality indicators, and presentation rounding. |

Pending team decisions include timezone and calendar, decimal rounding and derived calculations, null mappings and quarantine, category and provider aliases, cross-export identity and deduplication, tag and allocation mappings, telemetry interfaces, and reconciliation acceptance criteria. Database runtime validation remains pending.

## Changing the schema

Suggest changes through a PR from a feature branch. Ask affected module owners to review it before merging.
