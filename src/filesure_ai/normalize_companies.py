#!/usr/bin/env python3
"""
Add normalized company-name columns to a CSV.

Usage:
    python normalize_companies.py input.csv

Optional:
    python normalize_companies.py input.csv -o output.csv
    python normalize_companies.py input.csv --company-column "Company Name" --old-name-column "Old Name"

The original columns are preserved. Blank/missing old names stay blank.
"""

import argparse
import re
import unicodedata
from pathlib import Path

import pandas as pd


# Standardize common legal-suffix abbreviations without deleting them.
TOKEN_MAP = {
    "pvt": "private",
    "ltd": "limited",
    "co": "company",
    "corp": "corporation",
    "inc": "incorporated",
}


def normalize_company_name(value):
    """Normalize casing, punctuation, whitespace and common abbreviations."""
    if pd.isna(value):
        return ""

    text = str(value).strip()
    if not text:
        return ""

    # Make equivalent Unicode characters consistent.
    text = unicodedata.normalize("NFKC", text).casefold()

    # Treat '&' as the word 'and'.
    text = text.replace("&", " and ")

    # Replace punctuation/symbols with spaces; retain letters and numbers.
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"[\s_]+", " ", text).strip()

    # Standardize common company-name abbreviations.
    tokens = [TOKEN_MAP.get(token, token) for token in text.split()]
    return " ".join(tokens)


def main():
    parser = argparse.ArgumentParser(
        description="Add normalized current and previous company-name columns."
    )
    parser.add_argument("input_csv", help="Path to the input CSV file")
    parser.add_argument(
        "-o", "--output",
        help="Output CSV path (default: <input>_normalized.csv)"
    )
    parser.add_argument(
        "--company-column",
        default="name",
        help='Current company-name column (default: "name")'
    )
    parser.add_argument(
        "--old-name-column",
        default="old_name",
        help='Previous company-name column (default: "old_name")'
    )
    args = parser.parse_args()

    input_path = Path(args.input_csv)
    if not input_path.is_file():
        raise SystemExit(f"Input file not found: {input_path}")

    output_path = (
        Path(args.output)
        if args.output
        else input_path.with_name(f"{input_path.stem}_normalized{input_path.suffix}")
    )

    # Keep company numbers such as 001234 as text.
    df = pd.read_csv(input_path, dtype=str, keep_default_na=False)

    if args.company_column not in df.columns:
        raise SystemExit(
            f'Column "{args.company_column}" not found. '
            f"Available columns: {', '.join(df.columns)}"
        )

    if args.old_name_column not in df.columns:
        print(
            f'Note: old-name column "{args.old_name_column}" was not found. '
            "The normalized old-name column will be left blank."
        )
        old_names = pd.Series([""] * len(df), index=df.index)
    else:
        old_names = df[args.old_name_column]

    df["normalized_company_name"] = df[args.company_column].apply(
        normalize_company_name
    )
    df["normalized_old_company_name"] = old_names.apply(
        normalize_company_name
    )

    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"Processed {len(df)} company records.")
    print(f"Saved: {output_path.resolve()}")
    print("Added columns:")
    print("  - normalized company name")
    print("  - normalized old company name")


if __name__ == "__main__":
    main()
