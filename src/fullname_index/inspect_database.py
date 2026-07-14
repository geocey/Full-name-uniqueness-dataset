from __future__ import annotations

import argparse
from pathlib import Path

import duckdb


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect a generated DuckDB database.")
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--country")
    parser.add_argument("--limit", type=int, default=20)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    con = duckdb.connect(str(args.database.resolve()), read_only=True)

    try:
        tables = con.execute("SHOW TABLES").fetchall()
        print("Tables:")
        for table in tables:
            print(f"  {table[0]}")

        print("\nCountry totals:")
        for row in con.execute("""
            SELECT country_code, reference_records
            FROM country_totals
            ORDER BY country_code
        """).fetchall():
            print(f"  {row[0]}: {row[1]:,}")

        lookup_rows = con.execute(
            "SELECT COUNT(*) FROM full_name_country_lookup"
        ).fetchone()[0]
        print(f"\nTotal lookup rows: {lookup_rows:,}")

        if args.country:
            country = args.country.upper()
            print(f"\nTop {args.limit} full names for {country}:")
            rows = con.execute("""
                SELECT
                    full_name,
                    frequency,
                    probability,
                    self_information_bits
                FROM full_name_country_lookup
                WHERE country_code = ?
                ORDER BY frequency DESC, full_name
                LIMIT ?
            """, [country, args.limit]).fetchall()

            for name, frequency, probability, bits in rows:
                print(
                    f"  {name:40} "
                    f"frequency={frequency:,} "
                    f"probability={probability:.10g} "
                    f"bits={bits:.6f}"
                )
    finally:
        con.close()


if __name__ == "__main__":
    main()
