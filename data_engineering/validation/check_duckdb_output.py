# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.
import duckdb
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PARQUET_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "focus_sample_focus1.parquet"
)

con = duckdb.connect()

# Count billing records
result = con.execute(
    "SELECT COUNT(*) FROM read_parquet(?)",
    [str(PARQUET_FILE)]
).fetchone()

print("Total billing records:", result[0])

# Calculate total cost
result = con.execute(
    """
    SELECT
        SUM(BilledCost) AS total_billed_cost,
        SUM(EffectiveCost) AS total_effective_cost
    FROM read_parquet(?)
    """,
    [str(PARQUET_FILE)]
).fetchone()

print("Total Billed Cost:", result[0])
print("Total Effective Cost:", result[1])

# Analyze cost by service
result = con.execute(
    """
    SELECT
        ServiceName,
        SUM(BilledCost) AS total_cost
    FROM read_parquet(?)
    GROUP BY ServiceName
    ORDER BY total_cost DESC
    LIMIT 10
    """,
    [str(PARQUET_FILE)]
).fetchdf()

print("\nTop 10 services by billed cost:")
print(result)

con.close()