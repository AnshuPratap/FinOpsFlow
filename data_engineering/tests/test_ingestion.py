
import gzip
import pandas as pd
import pytest

from data_engineering.ingestion.load_billing_files import (
    discover_csv_files,
    iter_billing_chunks
)


def test_discover_csv_files(tmp_path):
    (tmp_path / "aws.csv").write_text(
        "BilledCost\n10\n",
        encoding="utf-8"
    )

    nested = tmp_path / "nested"
    nested.mkdir()

    with gzip.open(
        nested / "azure.csv.gz",
        "wt",
        encoding="utf-8"
    ) as file:
        file.write("BilledCost\n20\n")

    files = discover_csv_files(tmp_path)

    assert len(files) == 2
    assert {file.name for file in files} == {
        "aws.csv",
        "azure.csv.gz"
    }


def test_no_csv_files_raises_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        discover_csv_files(tmp_path)


def test_missing_folder_raises_error(tmp_path):
    missing = tmp_path / "missing"

    with pytest.raises(FileNotFoundError):
        discover_csv_files(missing)


def test_read_multiple_files_in_chunks(tmp_path):
    pd.DataFrame({
        "BilledCost": [10, 20, 30]
    }).to_csv(tmp_path / "aws.csv", index=False)

    pd.DataFrame({
        "BilledCost": [40, 50, 60]
    }).to_csv(tmp_path / "azure.csv", index=False)

    chunks = list(
        iter_billing_chunks(
            tmp_path,
            provider="aws",
            chunksize=2
        )
    )

    total_rows = sum(len(chunk) for _, chunk in chunks)

    assert total_rows == 6
    assert len(chunks) == 4

    for _, chunk in chunks:
        assert "_source_provider" in chunk.columns
        assert "_source_file" in chunk.columns
        assert (chunk["_source_provider"] == "AWS").all()


def test_invalid_chunksize_raises_error(tmp_path):
    with pytest.raises(ValueError):
        list(
            iter_billing_chunks(
                tmp_path,
                provider="aws",
                chunksize=0
            )
        )
