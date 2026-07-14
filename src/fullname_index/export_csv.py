from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

from .common import sql_path


EXCEL_MAX_ROWS = 1_048_576


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export a country or limited subset from DuckDB to CSV."
    )
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--country", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    country = args.country.strip().upper()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(args.database.resolve()), read_only=True)

    try:
        count = con.execute("""
            SELECT COUNT(*)
            FROM full_name_country_lookup
            WHERE country_code = ?
        """, [country]).fetchone()[0]

        export_rows = min(count, args.limit) if args.limit else count

        if export_rows > EXCEL_MAX_ROWS:
            print(
                f"WARNING: {export_rows:,} rows exceed Excel's "
                f"{EXCEL_MAX_ROWS:,}-row limit."
            )
            print("Use --limit 1000000 or a smaller value for Excel.")

        limit_sql = f"LIMIT {int(args.limit)}" if args.limit else ""

        con.execute(f"""
            COPY (
                SELECT *
                FROM full_name_country_lookup
                WHERE country_code = ?
                ORDER BY frequency DESC, full_name
                {limit_sql}
            )
            TO '{sql_path(output)}'
            (HEADER, DELIMITER ',')
        """, [country])

        print(f"Exported {export_rows:,} rows to {output}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
