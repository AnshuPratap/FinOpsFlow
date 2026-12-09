# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import pandas as pd
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "sample" / "focus" / "focus_sample.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "focus_sample_cleaned.csv"

# Read original dataset
df = pd.read_csv(INPUT_FILE, low_memory=False)

print("Original shape:", df.shape)

# 1. Remove unnecessary spaces from text columns
text_columns = df.select_dtypes(include=["object"]).columns

for column in text_columns:
    df[column] = df[column].str.strip()

# 2. Convert date columns into datetime
date_columns = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd"
]

for column in date_columns:
    df[column] = pd.to_datetime(
        df[column],
        errors="coerce"
    )

# 3. Ensure numeric columns have numeric types
numeric_columns = [
    "BilledCost",
    "EffectiveCost",
    "ContractedCost",
    "ContractedUnitPrice",
    "ListCost",
    "ListUnitPrice",
    "ConsumedQuantity",
    "PricingQuantity"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

# 4. Treat the row ID as an identifier, not a measurement
df["Id"] = df["Id"].astype("string")

# 5. Basic validation
print("\n========== VALIDATION ==========")

required_columns = [
    "BilledCost",
    "BillingAccountId",
    "BillingCurrency",
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargeCategory",
    "ChargePeriodStart",
    "ChargePeriodEnd",
    "EffectiveCost",
    "Id",
    "ProviderName",
    "ServiceName"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

print("Missing required columns:", missing_columns)

print(
    "Rows with invalid billing dates:",
    df[date_columns].isna().any(axis=1).sum()
)

print(
    "Duplicate row IDs:",
    df["Id"].duplicated().sum()
)

# Check date order
print(
    "Invalid billing period order:",
    (df["BillingPeriodStart"] > df["BillingPeriodEnd"]).sum()
)

print(
    "Invalid charge period order:",
    (df["ChargePeriodStart"] > df["ChargePeriodEnd"]).sum()
)

# 6. Save cleaned data
df.to_csv(OUTPUT_FILE, index=False)

print("\n========== CLEANING COMPLETED ==========")
print("Final shape:", df.shape)
print("Saved to:", OUTPUT_FILE)
