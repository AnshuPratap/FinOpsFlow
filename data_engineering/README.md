# FinOpsFlow – Data Engineering



## 1. Purpose



This directory contains the data ingestion, transformation, profiling, and validation workflows for the FinOpsFlow project.



There are two separate dataset workflows:



- **Main analysis workflow:** Uses the full FOCUS 1.0 sample dataset (`focus_data_table.csv.gz`), containing 5,488,359 rows and 44 columns.

- **Test-only workflow:** Uses the smaller `focus_sample.csv` dataset, containing 1,000 rows. It is intended for quick development and testing, not the project's main analysis.



Do not use results from the 1,000-row test dataset as results from the main analysis.



## 2. Main analysis dataset



| Property | Value |

|---|---|

| Dataset role | MAIN_ANALYSIS |

| Dataset | FOCUS 1.0 Full Sample Dataset |

| Source file | `data/sample/focus/focus_data_table.csv.gz` |

| Source format | Gzipped CSV |

| Rows | 5,488,359 |

| Columns | 44 |

| Chunks processed during manifest creation | 55 |

| Raw-preserving Parquet | `data/processed/focus_data_raw.parquet` |

| Manifest | `data_engineering/data/manifests/focus_large_dataset_manifest.json` |



The raw-preserving Parquet staging file stores all source columns as strings to preserve the original source values. It is not the final curated or typed dataset.



## 3. Main analysis workflow



Run commands from the repository root directory.



### Step 1 – Convert the full dataset to Parquet



```cmd

python -m data_engineering.transformation.convert_large_dataset --input data/sample/focus/focus_data_table.csv.gz --output data/processed/focus_data_raw.parquet --chunksize 100000

```



This reads the compressed CSV in chunks and creates the raw-preserving Parquet file.



### Step 2 – Create the main dataset ingestion manifest



```cmd

python -m data_engineering.ingestion.create_manifest --input-dir data/sample/focus --provider sample --chunksize 100000 --manifest data_engineering/data/manifests/focus_large_dataset_manifest.json

```



The manifest records the source file, row count, chunk count, and source columns. The `dataset_role` and other dataset-identification fields distinguish it as the main analysis dataset.



### Step 3 – Run profiling scripts



```cmd

python -m data_engineering.profiling.profile_raw_parquet

python -m data_engineering.profiling.profile_numeric_timestamps

python -m data_engineering.profiling.profile_categories

python -m data_engineering.profiling.profile_tags

```



These scripts read `data/processed/focus_data_raw.parquet`, which was generated from the full dataset.



### Step 4 – Run additional inspection and validation



```cmd

python -m data_engineering.profiling.inspect_timestamp_examples

python -m data_engineering.profiling.inspect_exceptional_tags

python -m data_engineering.validation.validate_period_order

```



These scripts also inspect or validate the full-dataset Parquet file.



`test_tags_conversion.py` is an experimental validation script that reads the full-dataset Parquet file. It is not a production transformation step.



## 4. Main workflow outputs



| Output | Location | Purpose |

|---|---|---|

| Raw-preserving Parquet | `data/processed/focus_data_raw.parquet` | Full dataset staging |

| Full dataset manifest | `data_engineering/data/manifests/focus_large_dataset_manifest.json` | Main dataset ingestion record |

| Missing-value profile | `data/reports/focus_missing_value_profile.csv` | Missing-value analysis |

| Numeric and timestamp profile | `data/reports/focus_numeric_timestamp_profile.csv` | Numeric precision and timestamp checks |

| Category profile | `data/reports/focus_category_profile.csv` | Categorical value counts |

| Tags profile | `data/reports/focus_tags_profile.csv` | Tags classification counts |

| Tags issues | `data/reports/focus_tags_issues.csv` | Exceptional Tags records |

| Period-order issues | `data/reports/period_order_issues.csv` | Billing and charge period validation |

| Report provenance | `data/reports/report_provenance.json` | Identifies the full dataset source for each main analysis report |
| Quality summary | `data/reports/FOCUS_DATA_QUALITY_SUMMARY.md` | Consolidated profiling findings |



The profiling and validation findings documented for the full dataset were obtained from 5,488,359 rows.



## 5. Test-only 1,000-row workflow



The smaller `focus_sample.csv` dataset is reserved for quick development and testing.



The following scripts belong to the sample workflow:



| Script | Purpose |

|---|---|

| `ingestion/inspect_dataset.py` | Inspects the 1,000-row sample |

| `transformation/clean_dataset.py` | Cleans the small sample |

| `transformation/convert_to_parquet.py` | Converts the cleaned sample to Parquet |

| `transformation/convert_focus_decimals.py` | Tests decimal conversion on the small sample |

| `validation/validate_focus_schema.py` | Validates the sample-derived cleaned Parquet |

| `validation/validate_focus_rules.py` | Tests FOCUS rules on the sample-derived output |

| `validation/inspect_charge_frequency.py` | Inspects sample-derived charge frequency |

| `validation/check_duckdb_output.py` | Checks sample-derived DuckDB output |

| `tests/test_duckdb.py` | Tests DuckDB using sample-derived data |



The historical manifest `data_engineering/data/manifests/sample_ingestion_manifest.json` records the 1,000-row test ingestion. It is retained as historical test evidence and must not be treated as the main dataset manifest.



Unit tests that generate temporary synthetic CSV files are also test-only and do not represent the main analysis dataset.



## 6. Data quality and transformation status



The full dataset has undergone ingestion checks and profiling, including:



- Row and column count verification.

- Missing-value profiling.

- Numeric field and decimal precision profiling.

- Timestamp format and validity checks.

- Billing and charge period-order validation.

- Categorical value profiling.

- Tags JSON classification and exceptional-record inspection.



The raw-preserving Parquet file has not been modified by these profiling steps.



Full FOCUS conformance and final curated transformations are not yet established. Decisions involving decimal types and precision, timezone interpretation, missing-value handling, category normalization, Tags conversion, deduplication, and quarantine should be confirmed by the team before implementation.



## 7. Important execution notes



- Run Python module commands from the repository root.

- The main profiling scripts use `data/processed/focus_data_raw.parquet`.

- Generate the raw-preserving Parquet file before running the main profiling workflow if it does not already exist.

- Do not substitute the 1,000-row test dataset for the full dataset in main analysis.

- Large source and generated data files are excluded from Git using `.gitignore`. Commit scripts, documentation, and appropriate small reports or manifests, not the large CSV or Parquet data files.
