
from pathlib import Path
from datetime import datetime
import csv
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
OUTPUT_FILE = Path("data/reports/period_order_issues.csv")

CHECKS = [
    ("BillingPeriodStart", "BillingPeriodEnd"),
    ("ChargePeriodStart", "ChargePeriodEnd"),
]

def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)

    total_rows = 0
    issue_counts = {f"{start}_vs_{end}": 0 for start, end in CHECKS}
    examples = []

    for batch in parquet_file.iter_batches(
        batch_size=100_000,
        columns=[
            "Id",
            "BillingPeriodStart",
            "BillingPeriodEnd",
            "ChargePeriodStart",
            "ChargePeriodEnd",
        ],
    ):
        data = batch.to_pydict()

        for i in range(batch.num_rows):
            total_rows += 1
            record_id = data["Id"][i]

            for start_col, end_col in CHECKS:
                start_value = data[start_col][i]
                end_value = data[end_col][i]
                check_name = f"{start_col}_vs_{end_col}"

                try:
                    start = datetime.fromisoformat(start_value)
                    end = datetime.fromisoformat(end_value)

                    if end <= start:
                        issue_counts[check_name] += 1

                        if len(examples) < 100:
                            examples.append({
                                "row_number": total_rows,
                                "Id": record_id,
                                "check": check_name,
                                "start_value": start_value,
                                "end_value": end_value,
                                "issue": "End is not after start",
                            })

                except (ValueError, TypeError):
                    issue_counts[check_name] += 1

                    if len(examples) < 100:
                        examples.append({
                            "row_number": total_rows,
                            "Id": record_id,
                            "check": check_name,
                            "start_value": start_value,
                            "end_value": end_value,
                            "issue": "Invalid timestamp",
                        })

        print(f"Checked {total_rows:,} rows")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "row_number",
        "Id",
        "check",
        "start_value",
        "end_value",
        "issue",
    ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(examples)

    print("\nPERIOD ORDER VALIDATION")
    print("=" * 55)
    print(f"Total rows checked: {total_rows:,}")

    for check, count in issue_counts.items():
        print(f"{check}: {count:,} issues")

    print(f"Report: {OUTPUT_FILE.resolve()}")
    print(f"Saved issue examples: {len(examples)}")


if __name__ == "__main__":
    main()
