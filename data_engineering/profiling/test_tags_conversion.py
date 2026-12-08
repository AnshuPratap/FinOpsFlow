
from pathlib import Path
import ast
import json
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
TARGET_ID = "3"


def convert_tags(value):
    first = ast.literal_eval(value)

    if not isinstance(first, str):
        raise ValueError("Expected an outer string")

    second = ast.literal_eval(first)

    if not isinstance(second, list):
        raise ValueError("Expected a list of key-value pairs")

    if not all(
        isinstance(item, tuple)
        and len(item) == 2
        and isinstance(item[0], str)
        and isinstance(item[1], str)
        for item in second
    ):
        raise ValueError("Invalid key-value pair structure")

    keys = [item[0] for item in second]

    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate keys found")

    result = dict(second)
    converted = json.dumps(
        result,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    # Verify that the JSON can be read back correctly.
    if json.loads(converted) != result:
        raise ValueError("JSON round-trip verification failed")

    return converted


def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)

    for batch in parquet_file.iter_batches(
        batch_size=100_000,
        columns=["Id", "Tags"],
    ):
        data = batch.to_pydict()

        for record_id, tags in zip(data["Id"], data["Tags"]):
            if record_id == TARGET_ID:
                converted = convert_tags(tags)

                print("Record ID:", record_id)
                print("Conversion: SUCCESS")
                print("Original value preserved: YES")
                print("Converted JSON:")
                print(json.dumps(
                    json.loads(converted),
                    indent=2,
                    ensure_ascii=False,
                ))
                return

    print("Target record not found")


if __name__ == "__main__":
    main()
