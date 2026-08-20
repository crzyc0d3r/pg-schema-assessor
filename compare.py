"""Compare two schema assessments and print a verdict.

Usage:  python compare.py baseline.sql improved.sql [--json report.json]

The comparison mirrors a simple A/B experiment: generate the same schema
twice under two conditions (for instance with and without doc-aware AI
tooling) and quantify the difference in indexes, constraints, automation,
and modern-Postgres feature usage.
"""

from __future__ import annotations

import argparse
import json

from assessor import assess, SchemaReport

METRICS = [
    ("tables", "Tables"),
    ("indexes", "Indexes"),
    ("partial_indexes", "  of which partial"),
    ("expression_indexes", "  of which expression"),
    ("check_constraints", "CHECK constraints"),
    ("foreign_keys", "Foreign keys"),
    ("unique_constraints", "UNIQUE constraints"),
    ("not_null_columns", "NOT NULL columns"),
    ("identity_columns", "IDENTITY columns (modern)"),
    ("serial_columns", "SERIAL columns (legacy)"),
    ("nulls_not_distinct", "NULLS NOT DISTINCT (PG15+)"),
    ("functions", "Functions"),
    ("triggers", "Triggers"),
]


def pct_change(a: int, b: int) -> str:
    if a == 0:
        return "new" if b else "-"
    return f"{(b - a) / a * 100:+.0f}%"


def print_table(base: SchemaReport, other: SchemaReport) -> None:
    print(f"{'metric':<28}{'baseline':>10}{'candidate':>11}{'change':>9}")
    print("-" * 58)
    for attr, label in METRICS:
        a, b = getattr(base, attr), getattr(other, attr)
        print(f"{label:<28}{a:>10}{b:>11}{pct_change(a, b):>9}")
    print("-" * 58)
    print(f"{'Constraints total':<28}{base.constraints:>10}"
          f"{other.constraints:>11}{pct_change(base.constraints, other.constraints):>9}")
    print(f"{'Automation (fn+trigger)':<28}{base.automation:>10}"
          f"{other.automation:>11}{pct_change(base.automation, other.automation):>9}")
    for r, name in ((base, "baseline"), (other, "candidate")):
        if r.generic_names:
            print(f"warning: generic table names in {name}: {', '.join(r.generic_names)}")
        if r.serial_columns and not r.identity_columns:
            print(f"warning: {name} uses legacy SERIAL and no IDENTITY columns")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--json", help="also write the raw numbers to this file")
    args = parser.parse_args()

    base, cand = assess(args.baseline), assess(args.candidate)
    print_table(base, cand)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"baseline": base.to_dict(), "candidate": cand.to_dict()},
                      fh, indent=2)
        print(f"wrote {args.json}")


if __name__ == "__main__":
    main()
