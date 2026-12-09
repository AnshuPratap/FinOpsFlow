# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import pandas as pd
from pathlib import Path

# Locate the main FinOpsFlow project folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# CSV file copied into the project
CSV_PATH = PROJECT_ROOT / "data" / "sample" / "focus" / "focus_sample.csv"

print("Reading dataset:", CSV_PATH)

# Load the CSV
df = pd.read_csv(CSV_PATH, low_memory=False)

# 1. Basic information
print("\n========== DATASET OVERVIEW ==========")
print("Number of rows:", df.shape[0])
print("Number of columns:", df.shape[1])

# 2. Column names
print("\n========== COLUMN NAMES ==========")
for column in df.columns:
    print(column)

# 3. Data types
print("\n========== DATA TYPES ==========")
print(df.dtypes)

# 4. Missing values
print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

# 5. Duplicate records
print("\n========== DUPLICATE RECORDS ==========")
print(df.duplicated().sum())

# 6. Preview
print("\n========== FIRST FIVE ROWS ==========")
print(df.head())
