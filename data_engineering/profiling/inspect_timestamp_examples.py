
from pathlib import Path
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")

TIMESTAMP_COLUMNS = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd",
]

def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)
    examples = {col: [] for col in TIMESTAMP_COLUMNS}

    for batch in parquet_file.iter_batches(
        batch_size=100_000,
        columns=TIMESTAMP_COLUMNS
    ):
        data = batch.to_pydict()

        for col in TIMESTAMP_COLUMNS:
            for value in data[col]:
                if (
                    value
                    and value not in examples[col]
                    and len(examples[col]) < 10
                ):
                    examples[col].append(value)

        if all(len(values) >= 10 for values in examples.values()):
            break

    print("\nTIMESTAMP EXAMPLES BY COLUMN")
    print("=" * 60)

    for col, values in examples.items():
        print(f"\n{col}:")
        for value in values:
            print(f"  {value}")

if __name__ == "__main__":
    main()
