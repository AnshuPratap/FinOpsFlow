
from pathlib import Path
import ast
import pyarrow.parquet as pq

INPUT_FILE = Path("data/processed/focus_data_raw.parquet")
TARGET_ID = "3"

def main():
    parquet_file = pq.ParquetFile(INPUT_FILE)

    for batch in parquet_file.iter_batches(
        batch_size=100_000,
        columns=["Id", "Tags"],
    ):
        data = batch.to_pydict()

        for record_id, tags in zip(data["Id"], data["Tags"]):
            if record_id == TARGET_ID:
                print("Record ID:", record_id)

                try:
                    first_parse = ast.literal_eval(tags)
                    print("First parse type:", type(first_parse).__name__)

                    second_parse = ast.literal_eval(first_parse)
                    print("Second parse type:", type(second_parse).__name__)

                    if isinstance(second_parse, list):
                        print("Number of entries:", len(second_parse))

                        valid_pairs = all(
                            isinstance(item, tuple)
                            and len(item) == 2
                            and isinstance(item[0], str)
                            and isinstance(item[1], str)
                            for item in second_parse
                        )

                        print("All entries are string key-value pairs:", valid_pairs)

                        if valid_pairs:
                            keys = [item[0] for item in second_parse]
                            print("Duplicate keys:", len(keys) != len(set(keys)))
                            print("\nParsed entries:")
                            for key, value in second_parse:
                                print(f"{key}: {value}")
                    else:
                        print("Unexpected second-level structure")

                except (ValueError, SyntaxError, TypeError) as error:
                    print("Parsing failed:", error)

                return

    print("Record not found")

if __name__ == "__main__":
    main()
