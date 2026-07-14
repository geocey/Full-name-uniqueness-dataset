from __future__ import annotations

import argparse
import math
from pathlib import Path

import duckdb

from .common import normalize_name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Query one full name.")
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--country", required=True)
    parser.add_argument("--first-name", required=True)
    parser.add_argument("--surname", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    country = args.country.strip().upper()
    first_name = normalize_name(args.first_name)
    surname = normalize_name(args.surname)

    con = duckdb.connect(str(args.database.resolve()), read_only=True)

    try:
        row = con.execute("""
            SELECT
                frequency,
                reference_records,
                probability,
                self_information_bits
            FROM full_name_country_lookup
            WHERE country_code = ?
              AND first_name = ?
              AND surname = ?
        """, [country, first_name, surname]).fetchone()

        if row:
            print(f"Country:               {country}")
            print(f"Full name:             {first_name} {surname}")
            print(f"Frequency:             {row[0]:,}")
            print(f"Reference records:     {row[1]:,}")
            print(f"Probability:           {row[2]:.12g}")
            print(f"Self-information bits: {row[3]:.6f}")
            return

        total = con.execute("""
            SELECT reference_records
            FROM country_totals
            WHERE country_code = ?
        """, [country]).fetchone()

        if not total:
            raise ValueError(f"Country {country} is not present in the database.")

        unseen_bits = math.log2(total[0] + 1)
        print("The full name was not observed in the selected country corpus.")
        print(f"Maximum-supported unseen estimate: {unseen_bits:.6f} bits")
    finally:
        con.close()


if __name__ == "__main__":
    main()
