
from pathlib import Path
from collections import Counter
import csv
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
OUTPUT_FILE = Path("data/reports/focus_category_profile.csv")

COLUMNS = [
    "ChargeCategory",
    "ChargeClass",
    "ChargeFrequency",
    "PricingCategory",
    "ServiceCategory",
    "BillingCurrency",
    "ProviderName",
]

def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)
    counters = {col: Counter() for col in COLUMNS}

    for batch in parquet_file.iter_batches(
        batch_size=100_000,
        columns=COLUMNS,
    ):
        data = batch.to_pydict()

        for col in COLUMNS:
            counters[col].update(
                value if value is not None else "<ACTUAL_NULL>"
                for value in data[col]
            )

        print(f"Profiled {batch.num_rows:,} rows in current batch")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["column", "value", "count"])

        for col, counter in counters.items():
            for value, count in counter.most_common():
                writer.writerow([col, value, count])

    print("\nCATEGORY PROFILE COMPLETED")
    for col, counter in counters.items():
        print(f"{col}: {len(counter):,} distinct values")

    print(f"Report saved: {OUTPUT_FILE.resolve()}")

if __name__ == "__main__":
    main()
