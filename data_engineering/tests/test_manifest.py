
import gzip
import json

import pandas as pd
import pytest

import data_engineering.ingestion.create_manifest as manifest_module

from data_engineering.ingestion.create_manifest import create_manifest


def test_manifest_records_csv_details(tmp_path):
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    pd.DataFrame({
        "BilledCost": [10, 20, 30],
        "ServiceName": ["EC2", "S3", "RDS"]
    }).to_csv(input_dir / "billing.csv", index=False)

    output = tmp_path / "output" / "manifest.json"

    manifest = create_manifest(
        input_dir,
        "aws",
        chunksize=2,
        output_path=output
    )

    assert output.exists()
    assert manifest["summary"]["files_discovered"] == 1
    assert manifest["summary"]["files_succeeded"] == 1
    assert manifest["summary"]["total_rows"] == 3
    assert manifest["summary"]["total_chunks"] == 2

    record = manifest["files"][0]

    assert record["source_file"] == "billing.csv"
    assert record["status"] == "success"
    assert record["file_size_bytes"] > 0
    assert set(record["source_columns"]) == {
        "BilledCost",
        "ServiceName"
    }


def test_manifest_reads_compressed_csv(tmp_path):
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    with gzip.open(
        input_dir / "billing.csv.gz",
        "wt",
        encoding="utf-8"
    ) as file:
        file.write("BilledCost\n10\n20\n")

    output = tmp_path / "manifest.json"

    manifest = create_manifest(
        input_dir,
        "azure",
        chunksize=100,
        output_path=output
    )

    assert manifest["summary"]["total_rows"] == 2
    assert manifest["files"][0]["status"] == "success"


def test_manifest_records_read_failure(tmp_path, monkeypatch):
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    (input_dir / "billing.csv").write_text(
        "BilledCost\n10\n",
        encoding="utf-8"
    )

    def fake_read_csv(*args, **kwargs):
        raise ValueError("Simulated CSV read error")

    monkeypatch.setattr(
        manifest_module.pd,
        "read_csv",
        fake_read_csv
    )

    output = tmp_path / "manifest.json"

    manifest = create_manifest(
        input_dir,
        "aws",
        chunksize=100,
        output_path=output
    )

    assert manifest["summary"]["files_failed"] == 1
    assert manifest["summary"]["files_succeeded"] == 0
    assert manifest["files"][0]["status"] == "failed"
    assert "Simulated CSV read error" in manifest["files"][0]["error"]


def test_manifest_json_is_valid(tmp_path):
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    pd.DataFrame({
        "BilledCost": [100]
    }).to_csv(input_dir / "billing.csv", index=False)

    output = tmp_path / "manifest.json"

    create_manifest(
        input_dir,
        "sample",
        chunksize=100,
        output_path=output
    )

    with output.open(encoding="utf-8") as file:
        loaded_json = json.load(file)

    assert loaded_json["provider"] == "SAMPLE"
    assert loaded_json["summary"]["total_rows"] == 1


def test_invalid_chunksize_raises_error(tmp_path):
    with pytest.raises(ValueError):
        create_manifest(
            tmp_path,
            "aws",
            chunksize=0,
            output_path=tmp_path / "manifest.json"
        )
