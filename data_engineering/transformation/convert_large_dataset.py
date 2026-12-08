
from pathlib import Path
import argparse

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def convert_csv_to_parquet(input_file, output_file, chunksize=100_000):

    input_file = Path(input_file)
    output_file = Path(output_file)

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")

    if chunksize <= 0:
        raise ValueError("Chunksize must be positive")

    output_file.parent.mkdir(parents=True, exist_ok=True)

    writer = None
    total_rows = 0
    total_chunks = 0
    expected_columns = None

    try:
        print("Starting large dataset conversion...")
        print(f"Input: {input_file}")
        print(f"Chunk size: {chunksize:,}")

        reader = pd.read_csv(
            input_file,
            compression="infer",
            chunksize=chunksize,
            dtype="string",
            keep_default_na=False,
            na_filter=False
        )

        for chunk in reader:

            current_columns = list(chunk.columns)

            if expected_columns is None:
                expected_columns = current_columns

            elif current_columns != expected_columns:
                raise ValueError(
                    "Column names or order changed between chunks"
                )

            table = pa.Table.from_pandas(
                chunk,
                preserve_index=False
            )

            if writer is None:
                writer = pq.ParquetWriter(
                    output_file,
                    table.schema,
                    compression="snappy"
                )

            writer.write_table(table)

            total_rows += len(chunk)
            total_chunks += 1

            print(
                f"Processed chunk {total_chunks}: "
                f"{len(chunk):,} rows | "
                f"Total: {total_rows:,} rows"
            )

        if writer is None:
            raise ValueError("Input CSV contains no data")

    finally:
        if writer is not None:
            writer.close()

    parquet_file = pq.ParquetFile(output_file)

    if parquet_file.metadata.num_rows != total_rows:
        raise RuntimeError("Parquet row count verification failed")

    if len(parquet_file.schema.names) != 44:
        raise RuntimeError(
            f"Expected 44 columns, found {len(parquet_file.schema.names)}"
        )

    print("\nCONVERSION COMPLETED SUCCESSFULLY")
    print("----------------------------------")
    print(f"Total rows: {total_rows:,}")
    print(f"Total chunks: {total_chunks}")
    print(f"Total columns: {len(parquet_file.schema.names)}")
    print(f"Output file: {output_file}")
    print(f"Output size: {output_file.stat().st_size:,} bytes")


def main():

    parser = argparse.ArgumentParser(
        description="Convert large compressed CSV to Parquet"
    )

    parser.add_argument("--input", required=True)
    parser.add_argument(
        "--output",
        default="data/processed/focus_data_raw.parquet"
    )
    parser.add_argument(
        "--chunksize",
        type=int,
        default=100_000
    )

    args = parser.parse_args()

    convert_csv_to_parquet(
        args.input,
        args.output,
        args.chunksize
    )


if __name__ == "__main__":
    main()
