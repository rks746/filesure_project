#!/usr/bin/env python3
"""CSV company search: exact identifiers/names plus weighted fuzzy/token matching.

Install: pip install pandas rapidfuzz
Run:     python search_engine.py companies_normalized.csv
Import:
    from search_engine import CompanySearch
    engine = CompanySearch("companies_normalized.csv")
    results = engine.search("ABC Technlogies", state="Telangana", status="Active")
"""
import argparse
import re
import unicodedata
from typing import Any

import pandas as pd
from rapidfuzz import fuzz

REQUIRED = {
    "company_number", "name", "old_name", "state",
    "incorporated", "status", "paid_up_capital_inr",
}
TOKEN_MAP = {"pvt": "private", "ltd": "limited", "co": "company",
             "corp": "corporation", "inc": "incorporated"}


def normalize_text(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    value = unicodedata.normalize("NFKC", str(value)).casefold().strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    value = re.sub(r"[\s_]+", " ", value).strip()
    return " ".join(TOKEN_MAP.get(t, t) for t in value.split())


def normalize_number(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"\s+", "", str(value)).upper()


class CompanySearch:
    """Search CSV records; similarity scores are not match probabilities."""

    def __init__(self, csv_path: str):
        self.df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
        missing = REQUIRED - set(self.df.columns)
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))

        # Compute normalized values internally; original CSV columns stay intact.
        self.df["_name_norm"] = self.df["name"].map(normalize_text)
        self.df["_old_norm"] = self.df["old_name"].map(normalize_text)
        self.df["_number_norm"] = self.df["company_number"].map(normalize_number)
        self.df["_state_norm"] = self.df["state"].map(normalize_text)
        self.df["_status_norm"] = self.df["status"].map(normalize_text)

    @staticmethod
    def weighted_score(query: str, candidate: str) -> float:
        if not query or not candidate:
            return 0.0
        # Character/whole-string similarity + word overlap + substring similarity.
        return round(
            0.50 * fuzz.WRatio(query, candidate)
            + 0.30 * fuzz.token_set_ratio(query, candidate)
            + 0.20 * fuzz.partial_ratio(query, candidate),
            2,
        )

    @staticmethod
    def _record(row, score: float, match_type: str) -> dict:
        return {
            "company_number": row["company_number"],
            "name": row["name"],
            "old_name": row["old_name"],
            "state": row["state"],
            "incorporated": row["incorporated"],
            "status": row["status"],
            "paid_up_capital_inr": row["paid_up_capital_inr"],
            "match_score": score,
            "match_type": match_type,
        }

    def search(self, query: str, state: str | None = None,
               status: str | None = None, limit: int = 3,
               min_score: float = 60.0) -> list[dict]:
        if not query or not query.strip() or limit <= 0:
            return []

        q = normalize_text(query)
        q_number = normalize_number(query)
        rows = self.df

        # Apply filters before matching.
        if state and state.strip():
            rows = rows[rows["_state_norm"] == normalize_text(state)]
        if status and status.strip():
            rows = rows[rows["_status_norm"] == normalize_text(status)]
        if rows.empty:
            return []

        # Company numbers are identifiers: exact matching only.
        number_hits = rows[rows["_number_norm"] == q_number] if q_number else rows.iloc[0:0]
        if not number_hits.empty:
            return [self._record(r, 100.0, "exact company number")
                    for _, r in number_hits.head(limit).iterrows()]

        # Exact current-name and old-name matches precede approximate matches.
        exact_hits = rows[
            (rows["_name_norm"] == q) | (rows["_old_norm"] == q)
        ].drop_duplicates(subset=["company_number"])

        exact_results = []
        for _, row in exact_hits.iterrows():
            kind = ("exact current name" if row["_name_norm"] == q
                    else "exact previous name")
            exact_results.append(self._record(row, 100.0, kind))

        exact_numbers = {r["company_number"] for r in exact_results}
        ranked = []
        for _, row in rows.iterrows():
            if row["company_number"] in exact_numbers:
                continue
            current = self.weighted_score(q, row["_name_norm"])
            previous = self.weighted_score(q, row["_old_norm"])
            if previous > current:
                score, field = previous, "previous name"
            else:
                score, field = current, "current name"
            if score >= min_score:
                ranked.append(self._record(
                    row, score, f"fuzzy/token match ({field})"
                ))

        ranked.sort(key=lambda r: (-r["match_score"],
                                   normalize_text(r["name"]),
                                   r["company_number"]))
        return (exact_results + ranked)[:limit]


def main():
    parser = argparse.ArgumentParser(description="Search company records in a CSV.")
    parser.add_argument("csv_path")
    parser.add_argument("--state", default=None)
    parser.add_argument("--status", default=None)
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--min-score", type=float, default=45.0)
    args = parser.parse_args()

    engine = CompanySearch(args.csv_path)
    print(f"Loaded {len(engine.df)} companies. Type 'exit' to quit.")
    while True:
        query = input("\nSearch name, old name, or company number: ").strip()
        if query.casefold() in {"exit", "quit"}:
            break
        results = engine.search(query, state=args.state, status=args.status,
                                limit=args.limit, min_score=args.min_score)
        if not results:
            print("No matches. Try a shorter name, an old name, or remove filters.")
            continue
        for i, r in enumerate(results, 1):
            print(f"\n{i}. {r['name']}")
            print(f"   Number: {r['company_number']}")
            print(f"   Name: {r['name']}")
            print(f"   Old name: {r['old_name'] or 'Not available'}")
            print(f"   State: {r['state']} | Status: {r['status']}")
            print(f"   Incorporated: {r['incorporated']}")
            print(f"   Status: {r['status']}")
            print(f"   Paid-up capital (INR): {r['paid_up_capital_inr']}")
            print(f"   Match: {r['match_type']} ({r['match_score']}/100)")


if __name__ == "__main__":
    main()
