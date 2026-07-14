from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

import duckdb

from .common import sql_path


def create_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE TABLE country_totals (
            country_code VARCHAR PRIMARY KEY,
            reference_records UBIGINT
        )
    """)

    con.execute("""
        CREATE TABLE full_name_country_lookup (
            country_code VARCHAR,
            first_name VARCHAR,
            surname VARCHAR,
            full_name VARCHAR,
            frequency UBIGINT,
            reference_records UBIGINT,
            probability DOUBLE,
            self_information_bits DOUBLE
        )
    """)


def process_country(
    con: duckdb.DuckDBPyConnection,
    csv_file: Path,
    country_code: str,
) -> tuple[int, int]:
    con.execute("DROP VIEW IF EXISTS current_rows")
    con.execute("DROP TABLE IF EXISTS current_frequency")

    con.execute(f"""
        CREATE TEMP VIEW current_rows AS
        SELECT
            NULLIF(lower(regexp_replace(trim(first_name), '\\s+', ' ', 'g')), '') AS first_name,
            NULLIF(lower(regexp_replace(trim(last_name), '\\s+', ' ', 'g')), '') AS surname
        FROM read_csv(
            '{sql_path(csv_file)}',
            header=false,
            columns={{
                'first_name': 'VARCHAR',
                'last_name': 'VARCHAR',
                'gender': 'VARCHAR',
                'country_code': 'VARCHAR'
            }},
            all_varchar=true,
            strict_mode=false,
            null_padding=true,
            parallel=false
        )
        WHERE NULLIF(trim(first_name), '') IS NOT NULL
          AND NULLIF(trim(last_name), '') IS NOT NULL
    """)

    con.execute("""
        CREATE TEMP TABLE current_frequency AS
        SELECT
            first_name,
            surname,
            COUNT(*)::UBIGINT AS frequency
        FROM current_rows
        GROUP BY first_name, surname
    """)

    reference_records = con.execute(
        "SELECT COALESCE(SUM(frequency), 0) FROM current_frequency"
    ).fetchone()[0]

    unique_names = con.execute(
        "SELECT COUNT(*) FROM current_frequency"
    ).fetchone()[0]

    con.execute(
        "INSERT INTO country_totals VALUES (?, ?)",
        [country_code, reference_records],
    )

    con.execute("""
        INSERT INTO full_name_country_lookup
        SELECT
            ?,
            first_name,
            surname,
            first_name || ' ' || surname,
            frequency,
            ?::UBIGINT,
            frequency::DOUBLE / ?::DOUBLE,
            -LOG2(frequency::DOUBLE / ?::DOUBLE)
        FROM current_frequency
    """, [country_code, reference_records, reference_records, reference_records])

    con.execute("DROP TABLE current_frequency")
    con.execute("DROP VIEW current_rows")
    con.execute("CHECKPOINT")

    return int(reference_records), int(unique_names)


def add_indexes(con: duckdb.DuckDBPyConnection) -> None:
    print("Creating lookup index...")
    con.execute("""
        CREATE INDEX idx_full_name_country
        ON full_name_country_lookup(country_code, first_name, surname)
    """)
    con.execute("CHECKPOINT")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a country-wise full-name DuckDB lookup database."
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--memory", default="2GB")
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_dir = args.input.resolve()
    output_dir = args.output.resolve()

    if not input_dir.is_dir():
        raise FileNotFoundError(f"Input folder does not exist: {input_dir}")

    csv_files = sorted(input_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    db_path = output_dir / "full_name_uniqueness.duckdb"
    temp_dir = output_dir / "duckdb_temp"

    if db_path.exists():
        if not args.overwrite:
            raise FileExistsError(
                f"{db_path} already exists. Use --overwrite to rebuild."
            )
        db_path.unlink()

    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path))

    try:
        con.execute(f"SET memory_limit='{args.memory}'")
        con.execute(f"SET threads={max(1, args.threads)}")
        con.execute("SET preserve_insertion_order=false")
        con.execute(f"SET temp_directory='{sql_path(temp_dir)}'")
        con.execute("SET enable_progress_bar=true")

        create_schema(con)

        print(f"Found {len(csv_files)} CSV files.")
        print(f"Output database: {db_path}")

        total_records = 0
        total_lookup_rows = 0

        for index, csv_file in enumerate(csv_files, start=1):
            country = csv_file.stem.upper()
            print(f"[{index}/{len(csv_files)}] Processing {csv_file.name}")

            records, unique_names = process_country(con, csv_file, country)
            total_records += records
            total_lookup_rows += unique_names

            print(f"  Valid full-name records: {records:,}")
            print(f"  Unique full names:       {unique_names:,}")

        add_indexes(con)

        con.execute(f"""
            COPY (
                SELECT * FROM country_totals ORDER BY country_code
            )
            TO '{sql_path(output_dir / "country_totals.csv")}'
            (HEADER, DELIMITER ',')
        """)

        print("\nCompleted successfully.")
        print(f"Valid source records: {total_records:,}")
        print(f"Lookup rows:         {total_lookup_rows:,}")
        print(f"Database:            {db_path}")

    finally:
        con.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped by user.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
