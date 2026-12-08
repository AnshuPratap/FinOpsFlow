
from pathlib import Path
import csv
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
OUTPUT_FILE = Path("data/reports/focus_missing_value_profile.csv")
BATCH_SIZE = 100_000


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    parquet_file = pq.ParquetFile(INPUT_FILE)
    columns = parquet_file.schema.names

    counts = {
        col: {
            "blank": 0,
            "NULL": 0,
            "null": 0,
            "NaN": 0,
            "actual_null": 0,
        }
        for col in columns
    }

    total_rows = 0

    for batch in parquet_file.iter_batches(batch_size=BATCH_SIZE):
        data = batch.to_pydict()
        total_rows += batch.num_rows

        for col in columns:
            values = data[col]

            counts[col]["blank"] += sum(
                value == "" for value in values if value is not None
            )
            counts[col]["NULL"] += sum(
                value == "NULL" for value in values
            )
            counts[col]["null"] += sum(
                value == "null" for value in values
            )
            counts[col]["NaN"] += sum(
                value == "NaN" for value in values
            )
            counts[col]["actual_null"] += sum(
                value is None for value in values
            )

        print(f"Profiled {total_rows:,} rows")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "column",
        "total_rows",
        "blank_count",
        "NULL_count",
        "null_count",
        "NaN_count",
        "actual_null_count",
        "total_missing",
        "missing_percentage",
    ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for col, values in counts.items():
            missing = sum(values.values())
            percentage = (missing / total_rows * 100) if total_rows else 0

            writer.writerow({
                "column": col,
                "total_rows": total_rows,
                "blank_count": values["blank"],
                "NULL_count": values["NULL"],
                "null_count": values["null"],
                "NaN_count": values["NaN"],
                "actual_null_count": values["actual_null"],
                "total_missing": missing,
                "missing_percentage": round(percentage, 4),
            })

    print("\nPROFILE REPORT SAVED")
    print(f"Rows profiled: {total_rows:,}")
    print(f"Columns profiled: {len(columns)}")
    print(f"Report: {OUTPUT_FILE.resolve()}")


if __name__ == "__main__":
    main()
