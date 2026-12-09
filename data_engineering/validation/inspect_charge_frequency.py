# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "focus_sample_focus1.parquet"
)

df = pq.read_table(INPUT_FILE).to_pandas()

allowed_values = {
    "One-Time",
    "Recurring",
    "Usage-Based"
}

print("========== ALL CHARGE FREQUENCY VALUES ==========")

print(df["ChargeFrequency"].value_counts(dropna=False))

# Find values that don't match the specification exactly
invalid = df[
    ~df["ChargeFrequency"].isin(allowed_values)
]

print("\n========== INVALID RECORDS ==========")

for _, row in invalid.iterrows():
    print("\nRecord ID:", row["x_Id"])
    print("ChargeCategory:", repr(row["ChargeCategory"]))
    print("ChargeFrequency:", repr(row["ChargeFrequency"]))
    print("ChargeDescription:", repr(row["ChargeDescription"]))

print("\nTotal invalid records:", len(invalid))
