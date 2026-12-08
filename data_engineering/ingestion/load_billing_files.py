
from pathlib import Path
import argparse
import pandas as pd


SUPPORTED_EXTENSIONS = (".csv", ".csv.gz")


def discover_csv_files(input_dir):
    """Find CSV and compressed CSV files recursively."""

    root = Path(input_dir)

    if not root.exists():
        raise FileNotFoundError(f"Folder does not exist: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    files = sorted(
        file for file in root.rglob("*")
        if file.is_file()
        and file.name.lower().endswith(SUPPORTED_EXTENSIONS)
    )

    if not files:
        raise FileNotFoundError(
            f"No CSV or CSV.GZ files found in {root}"
        )

    return files


def iter_billing_chunks(input_dir, provider, chunksize=100_000):
    """
    Read multiple billing CSV files in chunks.
    Original files are never modified.
    """

    if chunksize <= 0:
        raise ValueError("chunksize must be greater than zero")

    root = Path(input_dir)
    files = discover_csv_files(root)

    for file in files:
        print(f"Reading: {file.name}")

        try:
            reader = pd.read_csv(
                file,
                compression="infer",
                low_memory=False,
                chunksize=chunksize
            )

            for chunk in reader:
                # Add source information for traceability.
                chunk["_source_provider"] = provider.upper()
                chunk["_source_file"] = (
                    file.relative_to(root).as_posix()
                )

                yield file, chunk

        except Exception as error:
            raise RuntimeError(
                f"Failed to read {file}: {error}"
            ) from error


def main():
    parser = argparse.ArgumentParser(
        description="Load AWS, Azure or sample billing CSV files."
    )

    parser.add_argument(
        "--input-dir",
        required=True,
        help="Folder containing CSV or CSV.GZ files"
    )

    parser.add_argument(
        "--provider",
        required=True,
        choices=["aws", "azure", "sample"],
        help="Data source"
    )

    parser.add_argument(
        "--chunksize",
        type=int,
        default=100_000,
        help="Number of rows read at a time"
    )

    args = parser.parse_args()

    files = discover_csv_files(args.input_dir)

    total_rows = 0
    total_chunks = 0
    loaded_files = set()
    source_columns = set()

    print("\nStarting billing data ingestion...")
    print(f"Provider: {args.provider.upper()}")
    print(f"Files discovered: {len(files)}")

    for file, chunk in iter_billing_chunks(
        args.input_dir,
        args.provider,
        args.chunksize
    ):
        total_rows += len(chunk)
        total_chunks += 1
        loaded_files.add(file)

        source_columns.update(
            column for column in chunk.columns
            if column not in {
                "_source_provider",
                "_source_file"
            }
        )

    print("\nINGESTION SUMMARY")
    print("-------------------------")
    print(f"Files loaded: {len(loaded_files)}")
    print(f"Chunks loaded: {total_chunks}")
    print(f"Total rows loaded: {total_rows}")
    print(f"Source columns found: {len(source_columns)}")
    print("\nIngestion completed successfully.")


if __name__ == "__main__":
    main()
