# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "focus_sample_cleaned.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "focus_sample_cleaned.parquet"

date_columns = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd"
]

# Explicitly define columns whose types cannot be inferred
# correctly because all their values are NULL.
df = pd.read_csv(
    INPUT_FILE,
    parse_dates=date_columns,
    dtype={
        "Id": "string",
        "ChargeClass": "string",
        "CommitmentDiscountName": "string"
    },
    low_memory=False
)

# Save as Parquet
df.to_parquet(
    OUTPUT_FILE,
    engine="pyarrow",
    compression="snappy",
    index=False
)

# Read back and validate
table = pq.read_table(OUTPUT_FILE)
parquet_df = table.to_pandas()

print("========== PARQUET SCHEMA CHECK ==========")
print(table.schema)

print("\nChargeClass type:",
      table.schema.field("ChargeClass").type)

print("CommitmentDiscountName type:",
      table.schema.field("CommitmentDiscountName").type)

print("\n========== DATA INTEGRITY ==========")
print("Original rows:", len(df))
print("Parquet rows:", len(parquet_df))
print("Columns match:", list(df.columns) == list(parquet_df.columns))

assert table.schema.field("ChargeClass").type == pa.string()
assert table.schema.field("CommitmentDiscountName").type == pa.string()
assert len(df) == len(parquet_df)

print("\nSUCCESS: Parquet schema corrections verified!")
