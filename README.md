# Full-Name Uniqueness DuckDB Generator

This repository generates a country-wise full-name lookup database from country-separated CSV files.

The primary output is a DuckDB database rather than one very large CSV. This is more practical for datasets containing millions of distinct full names.

## Input format

Each source CSV must contain four columns without a header:

```text
first_name,last_name,gender,country_code
```

Example:

```text
Alice,Smith,F,GB
John,Smith,M,GB
Rajesh,Kumar,M,IN
```

Each country should normally be stored in a separate CSV file such as `GB.csv`, `IN.csv`, or `AE.csv`.

## Main output

```text
full_name_uniqueness.duckdb
```

The database contains:

### `country_totals`

| Column | Meaning |
|---|---|
| `country_code` | ISO alpha-2 country code |
| `reference_records` | Valid full-name records in that country |

### `full_name_country_lookup`

| Column | Meaning |
|---|---|
| `country_code` | Country code |
| `first_name` | Normalized first name |
| `surname` | Normalized surname |
| `full_name` | Combined normalized full name |
| `frequency` | Observed occurrence count |
| `reference_records` | Valid full-name records for that country |
| `probability` | `frequency / reference_records` |
| `self_information_bits` | `-log2(probability)` |

## Why DuckDB instead of one CSV?

A complete CSV may exceed Excel's row limit of 1,048,576 rows and may occupy tens of gigabytes. DuckDB keeps the lookup queryable without loading the entire table into memory.

CSV export is therefore optional and should normally be used only for:

- one selected country;
- a filtered name subset;
- the first few rows for inspection;
- research reporting.

## Installation

```bash
python -m pip install -r requirements.txt
```

## Generate the database

```bash
python -m fullname_index.generate_database \
  --input "D:\NameDataset" \
  --output "D:\NameOutput" \
  --memory 2GB \
  --threads 1 \
  --overwrite
```

On Windows Command Prompt, place the command on one line:

```cmd
python -m fullname_index.generate_database --input "D:\NameDataset" --output "D:\NameOutput" --memory 2GB --threads 1 --overwrite
```

## Inspect the database

Show database summary:

```bash
python -m fullname_index.inspect_database \
  --database "D:\NameOutput\full_name_uniqueness.duckdb"
```

Show the 20 most frequent UK full names:

```bash
python -m fullname_index.inspect_database \
  --database "D:\NameOutput\full_name_uniqueness.duckdb" \
  --country GB \
  --limit 20
```

Search a specific name:

```bash
python -m fullname_index.query_name \
  --database "D:\NameOutput\full_name_uniqueness.duckdb" \
  --country GB \
  --first-name Alice \
  --surname Smith
```

## Export an Excel-compatible subset

Export one country:

```bash
python -m fullname_index.export_csv \
  --database "D:\NameOutput\full_name_uniqueness.duckdb" \
  --country GB \
  --output "D:\NameOutput\GB_full_name_lookup.csv"
```

Export only the first 100,000 records:

```bash
python -m fullname_index.export_csv \
  --database "D:\NameOutput\full_name_uniqueness.duckdb" \
  --country GB \
  --limit 100000 \
  --output "D:\NameOutput\GB_sample.csv"
```

Before opening an exported CSV in Excel, ensure it contains no more than 1,048,576 rows.

## Open the database visually

You can use one of these approaches:

1. **DuckDB command-line interface**
2. **DBeaver** with the DuckDB extension/driver
3. **Python query scripts included in this repository**
4. **VS Code DuckDB extensions**, where available

The included Python scripts are the simplest and most reproducible option.
## Source dataset

This software was developed to process the Name Dataset created by Philippe Rémy:

- Repository: https://github.com/philipperemy/name-dataset
- Author: Philippe Rémy
- Dataset title: Name Dataset
- Licence: Apache License 2.0
- Data description: approximately 491 million name records from 106 countries

The original dataset is not included in this repository. Users must obtain it from the original source and comply with its licence and terms.

This repository provides only independent software for deriving country-wise full-name frequencies, empirical probabilities and Shannon self-information values.

## Reference corpus

The implementation was evaluated using the Name Dataset by Philippe Rémy, a large-scale name corpus containing country-separated personal-name records.

Rémy, P. Name Dataset. GitHub repository.
https://github.com/philipperemy/name-dataset

## Data note

The source corpus is not included in this repository. Download it from its original provider and follow its licence and terms. The generated probabilities represent empirical occurrence probabilities within the selected corpus, not exact national population probabilities.
