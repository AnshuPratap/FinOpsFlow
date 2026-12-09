# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from decimal import Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "sample" / "focus" / "focus_sample.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "focus_sample_focus1.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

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

DATE_COLUMNS = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd"
]

STRING_COLUMNS = [
    "AvailabilityZone", "BillingAccountId",
    "BillingAccountName", "BillingCurrency",
    "ChargeCategory", "ChargeClass",
    "ChargeDescription", "ChargeFrequency",
    "CommitmentDiscountCategory",
    "CommitmentDiscountId", "CommitmentDiscountName",
    "CommitmentDiscountStatus", "CommitmentDiscountType",
    "ConsumedUnit", "InvoiceIssuerName",
    "PricingCategory", "PricingUnit",
    "ProviderName", "PublisherName",
    "RegionId", "RegionName", "ResourceId",
    "ResourceName", "ResourceType",
    "ServiceCategory", "ServiceName",
    "SkuId", "SkuPriceId",
    "SubAccountId", "SubAccountName", "Tags", "Id"
]

# STEP 1: Read original CSV
df = pd.read_csv(
    INPUT_FILE,
    dtype={
        column: "string"
        for column in STRING_COLUMNS + DECIMAL_COLUMNS
    },
    parse_dates=DATE_COLUMNS,
    low_memory=False
)

print("Rows loaded:", len(df))

# STEP 2: Normalize ChargeFrequency
frequency = (
    df["ChargeFrequency"]
    .astype("string")
    .str.strip()
)

frequency_mapping = {
    "one-time": "One-Time",
    "recurring": "Recurring",
    "usage-based": "Usage-Based"
}

normalized = frequency.str.casefold().map(frequency_mapping)

df["ChargeFrequency"] = normalized.fillna(frequency)

changed_count = (
    (frequency.notna())
    & (frequency != df["ChargeFrequency"])
).sum()

print("ChargeFrequency values normalized:", changed_count)

print("\nChargeFrequency distribution:")
print(df["ChargeFrequency"].value_counts(dropna=False))

# STEP 3: Rename additional identifier
df.rename(columns={"Id": "x_Id"}, inplace=True)

# STEP 4: Build Arrow table
table = pa.Table.from_pandas(df, preserve_index=False)

# STEP 5: Convert numeric columns to Decimal
for column in DECIMAL_COLUMNS:

    decimal_values = []

    for value in df[column].tolist():

        if pd.isna(value) or str(value).strip() == "":
            decimal_values.append(None)
        else:
            decimal_values.append(
                Decimal(str(value).strip())
            )

    scale = max(
        [
            max(-value.as_tuple().exponent, 0)
            for value in decimal_values
            if value is not None
        ] or [0]
    )

    integer_digits = max(
        [
            max(
                len(value.as_tuple().digits)
                + value.as_tuple().exponent,
                0
            )
            for value in decimal_values
            if value is not None
        ] or [0]
    )

    precision = max(1, integer_digits + scale)

    if precision > 38:
        raise ValueError(
            f"{column} requires precision {precision}, "
            "which exceeds Decimal128 capacity."
        )

    arrow_type = pa.decimal128(precision, scale)

    array = pa.array(
        decimal_values,
        type=arrow_type
    )

    column_index = table.schema.get_field_index(column)

    table = table.set_column(
        column_index,
        column,
        array
    )

    print(
        f"{column}: decimal128({precision}, {scale})"
    )

# STEP 6: Write Parquet
pq.write_table(
    table,
    OUTPUT_FILE,
    compression="snappy"
)

# STEP 7: Read Parquet and verify
result = pq.read_table(OUTPUT_FILE)

print("\n========== FINAL PARQUET CHECK ==========")

print("Rows:", result.num_rows)
print("Columns:", result.num_columns)

# Verify decimal types
for column in DECIMAL_COLUMNS:
    field_type = result.schema.field(column).type

    assert pa.types.is_decimal(field_type), (
        f"{column} is not Decimal"
    )

# Verify custom identifier
assert "x_Id" in result.column_names
assert "Id" not in result.column_names

# Verify ChargeFrequency
allowed_frequencies = {
    "One-Time",
    "Recurring",
    "Usage-Based"
}

actual_frequencies = set(
    result.column("ChargeFrequency").to_pylist()
) - {None}

assert actual_frequencies.issubset(allowed_frequencies), (
    f"Unexpected ChargeFrequency values: "
    f"{actual_frequencies - allowed_frequencies}"
)

print("\nAll Decimal fields verified.")
print("Custom identifier retained as x_Id.")
print("ChargeFrequency values verified.")
print("\nSUCCESS: Corrected Parquet file created!")
print("Output:", OUTPUT_FILE)
