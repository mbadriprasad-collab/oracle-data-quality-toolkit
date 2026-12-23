#!/usr/bin/env python3
"""Data-quality checks for CSV extracts before an ETL / warehouse load.

The checks mirror the questions asked on production data loads:
are required fields populated, are business keys unique, and do
date / numeric columns actually parse?

Only the Python standard library is used, so the tool runs anywhere
Python 3.10+ is available.

Examples
--------
    python src/dq_check.py examples/sample_customers.csv \
        --key customer_id \
        --required customer_id,email \
        --date-columns signup_date \
        --numeric-columns credit_limit

    python src/dq_check.py extract.csv --key id --format json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

NULL_TOKENS = {"", "null", "none", "n/a", "na", "-"}


def is_null(value: str | None) -> bool:
    """Return True for empty cells and common null markers."""
    return value is None or value.strip().lower() in NULL_TOKENS


def split_columns(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def check_rows(
    rows: list[dict[str, str]],
    *,
    key_columns: list[str] | None = None,
    required_columns: list[str] | None = None,
    date_columns: list[str] | None = None,
    numeric_columns: list[str] | None = None,
    date_format: str = "%Y-%m-%d",
) -> dict:
    """Run data-quality checks over parsed CSV rows.

    Row numbers in the report are 1-based data row numbers, so row 1 is
    the first row after the header.
    """
    key_columns = key_columns or []
    required_columns = required_columns or []
    date_columns = date_columns or []
    numeric_columns = numeric_columns or []

    columns = list(rows[0].keys()) if rows else []
    known = set(columns)
    unknown = [
        column
        for column in key_columns + required_columns + date_columns + numeric_columns
        if column not in known
    ]
    if unknown:
        raise ValueError(
            "Unknown column(s): " + ", ".join(sorted(set(unknown)))
            + ". Available columns: " + ", ".join(columns)
        )

    null_counts = {
        column: sum(1 for row in rows if is_null(row.get(column)))
        for column in columns
    }

    required_violations: dict[str, list[int]] = {}
    for column in required_columns:
        bad_rows = [
            index
            for index, row in enumerate(rows, start=1)
            if is_null(row.get(column))
        ]
        if bad_rows:
            required_violations[column] = bad_rows

    duplicate_keys: list[dict] = []
    if key_columns:
        key_counter = Counter(
            tuple((row.get(column) or "").strip() for column in key_columns)
            for row in rows
        )
        for key, count in sorted(key_counter.items()):
            if count > 1:
                duplicate_keys.append(
                    {"key": dict(zip(key_columns, key)), "count": count}
                )

    full_row_counter = Counter(
        tuple((row.get(column) or "").strip() for column in columns) for row in rows
    )
    duplicate_full_rows = sum(
        count - 1 for count in full_row_counter.values() if count > 1
    )

    invalid_dates: dict[str, list[int]] = {}
    for column in date_columns:
        bad_rows = []
        for index, row in enumerate(rows, start=1):
            value = (row.get(column) or "").strip()
            if is_null(value):
                continue
            try:
                datetime.strptime(value, date_format)
            except ValueError:
                bad_rows.append(index)
        if bad_rows:
            invalid_dates[column] = bad_rows

    invalid_numbers: dict[str, list[int]] = {}
    for column in numeric_columns:
        bad_rows = []
        for index, row in enumerate(rows, start=1):
            value = (row.get(column) or "").strip().replace(",", "")
            if is_null(value):
                continue
            try:
                Decimal(value)
            except InvalidOperation:
                bad_rows.append(index)
        if bad_rows:
            invalid_numbers[column] = bad_rows

    issue_count = (
        sum(len(v) for v in required_violations.values())
        + sum(item["count"] - 1 for item in duplicate_keys)
        + duplicate_full_rows
        + sum(len(v) for v in invalid_dates.values())
        + sum(len(v) for v in invalid_numbers.values())
    )

    return {
        "row_count": len(rows),
        "columns": columns,
        "null_counts": null_counts,
        "required_violations": required_violations,
        "duplicate_keys": duplicate_keys,
        "duplicate_full_rows": duplicate_full_rows,
        "invalid_dates": invalid_dates,
        "invalid_numbers": invalid_numbers,
        "issue_count": issue_count,
        "passed": issue_count == 0,
    }


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path} has no header row")
        return [dict(row) for row in reader]


def format_text(report: dict) -> str:
    lines = [
        f"Rows checked: {report['row_count']}",
        f"Columns: {', '.join(report['columns'])}",
        "",
        "Null counts:",
    ]
    lines.extend(
        f"  {column}: {count}"
        for column, count in report["null_counts"].items()
    )

    def section(title: str, values: dict) -> None:
        lines.append("")
        lines.append(title)
        if not values:
            lines.append("  none")
        for column, bad_rows in values.items():
            lines.append(f"  {column}: rows {bad_rows}")

    section("Required-field violations:", report["required_violations"])

    lines.append("")
    lines.append("Duplicate business keys:")
    if not report["duplicate_keys"]:
        lines.append("  none")
    for item in report["duplicate_keys"]:
        lines.append(f"  {item['key']} appears {item['count']} times")

    lines.append("")
    lines.append(f"Duplicate full rows (extra copies): {report['duplicate_full_rows']}")

    section("Invalid dates:", report["invalid_dates"])
    section("Invalid numbers:", report["invalid_numbers"])

    lines.append("")
    lines.append(
        "Result: PASS - no issues found"
        if report["passed"]
        else f"Result: FAIL - {report['issue_count']} issue(s) found"
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run data-quality checks on a CSV extract before loading it."
    )
    parser.add_argument("csv_file", type=Path, help="CSV file to check")
    parser.add_argument("--key", help="Business key column(s), comma-separated")
    parser.add_argument("--required", help="Required column(s), comma-separated")
    parser.add_argument("--date-columns", help="Date column(s), comma-separated")
    parser.add_argument(
        "--numeric-columns", help="Numeric column(s), comma-separated"
    )
    parser.add_argument(
        "--date-format",
        default="%Y-%m-%d",
        help="Expected date format (default: %%Y-%%m-%%d)",
    )
    parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="Report format"
    )
    parser.add_argument(
        "--fail-on-issues",
        action="store_true",
        help="Exit with status 1 when issues are found (useful in pipelines)",
    )
    args = parser.parse_args(argv)

    try:
        rows = load_csv(args.csv_file)
        report = check_rows(
            rows,
            key_columns=split_columns(args.key),
            required_columns=split_columns(args.required),
            date_columns=split_columns(args.date_columns),
            numeric_columns=split_columns(args.numeric_columns),
            date_format=args.date_format,
        )
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_text(report))

    if args.fail_on_issues and not report["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
