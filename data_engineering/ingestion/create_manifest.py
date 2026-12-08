
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from data_engineering.ingestion.load_billing_files import (
    discover_csv_files
)


def create_manifest(input_dir, provider, chunksize, output_path):
    if chunksize <= 0:
        raise ValueError("chunksize must be greater than zero")

    root = Path(input_dir)
    files = discover_csv_files(root)

    file_records = []

    for file in files:
        record = {
            "provider": provider.upper(),
            "source_file": file.relative_to(root).as_posix(),
            "file_size_bytes": file.stat().st_size,
            "rows_read": 0,
            "chunks_read": 0,
            "source_columns": [],
            "status": "success",
            "error": None
        }

        try:
            reader = pd.read_csv(
                file,
                compression="infer",
                low_memory=False,
                chunksize=chunksize
            )

            columns = set()

            for chunk in reader:
                record["rows_read"] += len(chunk)
                record["chunks_read"] += 1
                columns.update(chunk.columns)

            record["source_columns"] = sorted(columns)

        except Exception as error:
            record["status"] = "failed"
            record["error"] = str(error)

        file_records.append(record)

    summary = {
        "files_discovered": len(files),
        "files_succeeded": sum(
            item["status"] == "success"
            for item in file_records
        ),
        "files_failed": sum(
            item["status"] == "failed"
            for item in file_records
        ),
        "total_rows": sum(
            item["rows_read"] for item in file_records
        ),
        "total_chunks": sum(
            item["chunks_read"] for item in file_records
        )
    }

    manifest = {
        "provider": provider.upper(),
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "input_directory": str(root),
        "chunksize": chunksize,
        "summary": summary,
        "files": file_records
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path.write_text(
        json.dumps(manifest, indent=4),
        encoding="utf-8"
    )

    return manifest


def main():
    parser = argparse.ArgumentParser(
        description="Generate a billing ingestion manifest."
    )

    parser.add_argument("--input-dir", required=True)
    parser.add_argument(
        "--provider",
        required=True,
        choices=["aws", "azure", "sample"]
    )
    parser.add_argument(
        "--chunksize",
        type=int,
        default=100_000
    )
    parser.add_argument(
        "--manifest",
        default=None
    )

    args = parser.parse_args()

    output_path = args.manifest or (
        Path("data_engineering/data/manifests")
        / f"{args.provider}_ingestion_manifest.json"
    )

    manifest = create_manifest(
        args.input_dir,
        args.provider,
        args.chunksize,
        output_path
    )

    print("\nINGESTION MANIFEST CREATED")
    print("--------------------------")
    print(f"Files discovered: {manifest['summary']['files_discovered']}")
    print(f"Files succeeded: {manifest['summary']['files_succeeded']}")
    print(f"Files failed: {manifest['summary']['files_failed']}")
    print(f"Total rows: {manifest['summary']['total_rows']}")
    print(f"Total chunks: {manifest['summary']['total_chunks']}")
    print(f"Manifest saved: {output_path}")

    if manifest["summary"]["files_failed"] > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
