
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import datetime
import csv
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
OUTPUT_FILE = Path("data/reports/focus_numeric_timestamp_profile.csv")

DECIMAL_COLUMNS = [
    "BilledCost",
    "ConsumedQuantity",
    "ContractedCost",
    "ContractedUnitPrice",
    "EffectiveCost",
    "ListCost",
    "ListUnitPrice",
    "PricingQuantity",
]

TIMESTAMP_COLUMNS = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd",
]

MISSING = {"", "NULL", "null", "NaN"}


def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)

    stats = {}

    for col in DECIMAL_COLUMNS:
        stats[col] = {
            "type": "decimal",
            "values": 0,
            "missing": 0,
            "invalid": 0,
            "max_integer_digits": 0,
            "max_fractional_digits": 0,
            "max_precision": 0,
        }

    for col in TIMESTAMP_COLUMNS:
        stats[col] = {
            "type": "timestamp",
            "values": 0,
            "missing": 0,
            "invalid": 0,
            "offset_bearing": 0,
            "offset_free": 0,
        }

    for batch in parquet_file.iter_batches(batch_size=100_000):
        data = batch.to_pydict()

        for col in DECIMAL_COLUMNS:
            for value in data[col]:
                if value is None or value in MISSING:
                    stats[col]["missing"] += 1
                    continue

                try:
                    number = Decimal(value)

                    if not number.is_finite():
                        raise InvalidOperation

                    parts = number.as_tuple()
                    scale = max(0, -parts.exponent)
                    integer_digits = max(0, number.copy_abs().adjusted() + 1) if number else 0
                    precision = integer_digits + scale

                    stats[col]["values"] += 1
                    stats[col]["max_integer_digits"] = max(
                        stats[col]["max_integer_digits"],
                        integer_digits,
                    )
                    stats[col]["max_fractional_digits"] = max(
                        stats[col]["max_fractional_digits"],
                        scale,
                    )
                    stats[col]["max_precision"] = max(
                        stats[col]["max_precision"],
                        precision,
                    )

                except (InvalidOperation, ValueError):
                    stats[col]["invalid"] += 1

        for col in TIMESTAMP_COLUMNS:
            for value in data[col]:
                if value is None or value in MISSING:
                    stats[col]["missing"] += 1
                    continue

                try:
                    parsed = datetime.fromisoformat(
                        value.replace("Z", "+00:00")
                    )

                    stats[col]["values"] += 1

                    if parsed.utcoffset() is None:
                        stats[col]["offset_free"] += 1
                    else:
                        stats[col]["offset_bearing"] += 1

                except ValueError:
                    stats[col]["invalid"] += 1

    fields = [
        "column", "type", "valid_values", "missing", "invalid",
        "max_integer_digits", "max_fractional_digits",
        "max_precision", "offset_bearing", "offset_free",
    ]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for col, values in stats.items():
            writer.writerow({
                "column": col,
                "type": values["type"],
                "valid_values": values["values"],
                "missing": values["missing"],
                "invalid": values["invalid"],
                "max_integer_digits": values.get("max_integer_digits", ""),
                "max_fractional_digits": values.get("max_fractional_digits", ""),
                "max_precision": values.get("max_precision", ""),
                "offset_bearing": values.get("offset_bearing", ""),
                "offset_free": values.get("offset_free", ""),
            })

    print("\nNUMERIC AND TIMESTAMP PROFILE COMPLETED")
    print(f"Columns profiled: {len(stats)}")
    print(f"Report saved: {OUTPUT_FILE.resolve()}")

    for col, values in stats.items():
        print(
            f"{col}: valid={values['values']:,}, "
            f"missing={values['missing']:,}, "
            f"invalid={values['invalid']:,}"
        )


if __name__ == "__main__":
    main()
