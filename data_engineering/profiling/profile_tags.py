
from pathlib import Path
from collections import Counter
import json
import csv
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
SUMMARY_FILE = Path("data/reports/focus_tags_profile.csv")
ISSUES_FILE = Path("data/reports/focus_tags_issues.csv")

def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)

    counts = Counter()
    examples = []
    total_rows = 0

    for batch in parquet_file.iter_batches(
        batch_size=100_000,
        columns=["Id", "Tags"],
    ):
        data = batch.to_pydict()

        for record_id, value in zip(data["Id"], data["Tags"]):
            total_rows += 1

            if value is None or value in ("", "NULL", "null", "NaN"):
                counts["missing"] += 1
                continue

            duplicate_found = []

            def object_hook(pairs):
                result = {}
                for key, item in pairs:
                    if key in result:
                        duplicate_found.append(key)
                    result[key] = item
                return result

            try:
                parsed = json.loads(value, object_pairs_hook=object_hook)

                if not isinstance(parsed, dict):
                    counts["valid_non_object_json"] += 1
                    issue = "Valid JSON, but not an object"

                elif duplicate_found:
                    counts["valid_object_with_duplicate_keys"] += 1
                    issue = "Duplicate JSON object keys"

                else:
                    counts["valid_object"] += 1
                    issue = None

            except json.JSONDecodeError:
                counts["invalid_json"] += 1
                issue = "Invalid JSON"

            if issue and len(examples) < 100:
                examples.append({
                    "Id": record_id,
                    "issue": issue,
                    "Tags_sample": value[:500],
                })

        print(f"Profiled {total_rows:,} rows")

    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)

    with SUMMARY_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["classification", "count"])
        for name, count in counts.items():
            writer.writerow([name, count])

    with ISSUES_FILE.open("w", newline="", encoding="utf-8") as file:
        fields = ["Id", "issue", "Tags_sample"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(examples)

    print("\nTAGS PROFILE COMPLETED")
    print(f"Total rows: {total_rows:,}")

    for name, count in counts.items():
        print(f"{name}: {count:,}")

    print(f"Summary: {SUMMARY_FILE.resolve()}")
    print(f"Issue examples: {ISSUES_FILE.resolve()}")


if __name__ == "__main__":
    main()
