## Dataset Source and Scope

- Dataset role: **MAIN_ANALYSIS**
- Dataset: FOCUS 1.0 Full Sample Dataset
- Source file: `data/sample/focus/focus_data_table.csv.gz`
- Records: 5,488,359
- Columns: 44
- Staging file: `data/processed/focus_data_raw.parquet`
- Main manifest: `data_engineering/data/manifests/focus_large_dataset_manifest.json`
- Separate test dataset: `focus_sample.csv` (1,000 rows), labelled **TEST_ONLY** in `data_engineering/data/manifests/sample_ingestion_manifest.json`.

All profiling and validation findings in this summary refer to the full MAIN_ANALYSIS dataset, not the 1,000-row test sample.


# FinOpsFlow - FOCUS Data Quality Summary

## 1. Dataset Information

- Dataset: FOCUS Sample Data
- FOCUS version: 1.0
- Total records: 5,488,359
- Total columns: 44
- Raw input: Compressed CSV
- Staging output: Parquet with Snappy compression
- Parquet output size: 336,444,465 bytes
- Processing method: Chunk-based ingestion
- Chunk size: 100,000 rows
- Total chunks: 55

## 2. Missing Value Profiling

- Empty strings and literal NULL values were profiled separately.
- No actual Parquet null values were found.
- No lowercase null or NaN tokens were found.
- Missing values are not automatically treated as zero.
- Optional fields require field-specific handling.

Report: focus_missing_value_profile.csv

## 3. Numeric Field Profiling

Eight numeric fields were profiled:

- BilledCost
- ConsumedQuantity
- ContractedCost
- ContractedUnitPrice
- EffectiveCost
- ListCost
- ListUnitPrice
- PricingQuantity

No invalid numeric values were detected.

Maximum observed fractional precision:
- ListUnitPrice: 17 digits
- ConsumedQuantity: 15 digits
- Other fields: 11 digits

Final decimal types and rounding policies require team approval.

Report: focus_numeric_timestamp_profile.csv

## 4. Timestamp Profiling

Four timestamp fields were profiled:

- BillingPeriodStart
- BillingPeriodEnd
- ChargePeriodStart
- ChargePeriodEnd

All 5,488,359 records contain valid values in each field.

Observed format: YYYY-MM-DD HH:MM:SS

All timestamps are timezone-naive.

No UTC conversion has been applied.

Timezone interpretation requires team confirmation.

## 5. Period Order Validation

- BillingPeriodEnd after BillingPeriodStart: 0 issues.
- ChargePeriodEnd after ChargePeriodStart: 0 issues.
- Total records checked: 5,488,359.

Report: period_order_issues.csv

## 6. Categorical Profiling

Distinct values observed:

- ChargeCategory: 6
- ChargeClass: 2
- ChargeFrequency: 5
- PricingCategory: 6
- ServiceCategory: 19
- BillingCurrency: 2
- ProviderName: 4

Potential normalization candidates include:
- Usage / usage
- Usage-Based / Usage-based
- Standard / standard
- Other / Others

These mappings require review before normalization.

Report: focus_category_profile.csv

## 7. Tags Profiling

- Missing Tags: 1,736,090
- Valid JSON objects: 3,752,268
- Valid non-object JSON: 1
- Invalid JSON: 0
- Duplicate-key objects: 0

One exceptional record (Id = 3) contains a Python-style list of 12 string key-value pairs inside a quoted string.

A safe conversion test using ast.literal_eval and JSON round-trip validation passed.

Original Tags content remains unchanged in the raw Parquet file.

Reports:
- focus_tags_profile.csv
- focus_tags_issues.csv

## 8. Current Data Engineering Output

Raw-preserving Parquet file:

data/processed/focus_data_raw.parquet

Profiling and validation reports:

data/reports/

## 9. Pending Team Decisions

1. Decimal precision and scale.
2. Decimal rounding policy.
3. Timestamp timezone interpretation.
4. Missing-value handling rules.
5. Category normalization mappings.
6. Exceptional Tags conversion policy.
7. Data-quality quarantine rules.
8. Final curated schema approval.

## 10. Current Conclusion

The full dataset has been ingested and converted into Parquet successfully.

Initial profiling and selected validation checks have been completed.

The raw-preserving staging dataset remains unchanged.

Final cleaning, type conversion, and production FOCUS conformance are pending approval of the transformation rules.
