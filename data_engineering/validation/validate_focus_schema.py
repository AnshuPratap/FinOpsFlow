# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import json
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PARQUET_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "focus_sample_cleaned.parquet"
)

# Official FOCUS 1.0 Cost and Usage columns
FOCUS_COLUMNS = [
    "AvailabilityZone",
    "BilledCost",
    "BillingAccountId",
    "BillingAccountName",
    "BillingCurrency",
    "BillingPeriodEnd",
    "BillingPeriodStart",
    "ChargeCategory",
    "ChargeClass",
    "ChargeDescription",
    "ChargeFrequency",
    "ChargePeriodEnd",
    "ChargePeriodStart",
    "CommitmentDiscountCategory",
    "CommitmentDiscountId",
    "CommitmentDiscountName",
    "CommitmentDiscountStatus",
    "CommitmentDiscountType",
    "ConsumedQuantity",
    "ConsumedUnit",
    "ContractedCost",
    "ContractedUnitPrice",
    "EffectiveCost",
    "InvoiceIssuerName",
    "ListCost",
    "ListUnitPrice",
    "PricingCategory",
    "PricingQuantity",
    "PricingUnit",
    "ProviderName",
    "PublisherName",
    "RegionId",
    "RegionName",
    "ResourceId",
    "ResourceName",
    "ResourceType",
    "ServiceCategory",
    "ServiceName",
    "SkuId",
    "SkuPriceId",
    "SubAccountId",
    "SubAccountName",
    "Tags"
]

DATE_COLUMNS = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd"
]

DECIMAL_COLUMNS = [
    "BilledCost",
    "ConsumedQuantity",
    "ContractedCost",
    "ContractedUnitPrice",
    "EffectiveCost",
    "ListCost",
    "ListUnitPrice",
    "PricingQuantity"
]

print("Loading Parquet file...")
table = pq.read_table(PARQUET_FILE)

actual_columns = table.column_names

# 1. Column validation
missing_columns = sorted(
    set(FOCUS_COLUMNS) - set(actual_columns)
)

extra_columns = sorted(
    set(actual_columns) - set(FOCUS_COLUMNS)
)

print("\n========== COLUMN VALIDATION ==========")
print("Expected FOCUS columns:", len(FOCUS_COLUMNS))
print("Actual columns:", len(actual_columns))
print("Missing columns:", missing_columns)
print("Additional columns:", extra_columns)

# 2. Data type validation
type_errors = []

for column in FOCUS_COLUMNS:
    field_type = table.schema.field(column).type

    if column in DATE_COLUMNS:
        valid = pa.types.is_timestamp(field_type)

    elif column in DECIMAL_COLUMNS:
        valid = pa.types.is_decimal(field_type)

    elif column == "Tags":
        # JSON is stored as text in this Parquet representation.
        valid = pa.types.is_string(field_type)

    else:
        valid = pa.types.is_string(field_type)

    if not valid:
        type_errors.append(
            f"{column}: actual={field_type}"
        )

print("\n========== DATA TYPE VALIDATION ==========")

if type_errors:
    for error in type_errors:
        print("TYPE REVIEW NEEDED:", error)
else:
    print("All checked column types match.")

# 3. Tags JSON validation
df = table.to_pandas()

invalid_tags = 0

for value in df["Tags"].dropna():
    try:
        json.loads(value)
    except (json.JSONDecodeError, TypeError):
        invalid_tags += 1

print("\n========== TAG VALIDATION ==========")
print("Invalid JSON tag values:", invalid_tags)

# 4. Final summary
print("\n========== VALIDATION SUMMARY ==========")
print("Missing FOCUS columns:", len(missing_columns))
print("Additional columns:", len(extra_columns))
print("Data type issues:", len(type_errors))
print("Invalid Tags JSON:", invalid_tags)

print("\nNote: Decimal fields currently need special attention.")
print("Additional columns need a team decision.")

if not missing_columns and not type_errors and invalid_tags == 0:
    print("\nFOCUS COLUMN AND TYPE CHECKS PASSED.")
else:
    print("\nFOCUS VALIDATION NEEDS FURTHER WORK.")
