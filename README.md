# Oracle Data Quality Toolkit

Practical data-quality checks for ETL and data-warehouse loads, written
from production-support experience with Oracle SQL/PL-SQL, ETL pipelines
and banking data.

The toolkit has two parts:

1. **A Python CSV checker** (`src/dq_check.py`) that validates an extract
   *before* it is loaded — required fields, duplicate business keys,
   duplicate rows, and date/numeric formats. Standard library only.
2. **Oracle SQL scripts** (`sql/oracle/`) for checks *inside* the
   database — null/duplicate checks on staging tables, source-to-target
   reconciliation, and a small load-audit table for support teams.

## Quick start

```bash
python src/dq_check.py examples/sample_customers.csv \
    --key customer_id \
    --required customer_id,email \
    --date-columns signup_date \
    --numeric-columns credit_limit
```

The sample file deliberately contains a missing email, a duplicate
customer, a wrongly formatted date and a non-numeric credit limit, so
the report shows each kind of issue with its row number.

Useful options:

- `--format json` — machine-readable report for a pipeline or dashboard.
- `--fail-on-issues` — exit status 1 when issues are found, so a
  scheduler can stop the load instead of loading bad data.
- `--date-format %d-%m-%Y` — when the extract does not use ISO dates.
- Composite keys: `--key customer_id,account_id`.

## Oracle scripts

| Script | Purpose |
| --- | --- |
| `sql/oracle/01_null_and_duplicate_checks.sql` | Required-field, duplicate-key and null-profile checks on a staging table |
| `sql/oracle/02_reconciliation_checks.sql` | Row-count, missing-key and control-total reconciliation after a load |
| `sql/oracle/03_load_audit.sql` | `etl_load_audit` table, logging procedure and latest-run report |

Replace the example table and column names (`stg_customer`,
`dim_customer`, …) with your own before running.

## Why these checks

Most load failures and reporting mismatches trace back to a short list
of causes: a required field arriving empty, a business key duplicated
in the extract, a date or amount that does not parse, or source and
target quietly disagreeing after the load. Checking those four things
on every load — and recording the result in an audit table — catches
problems while they are still cheap to fix.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Author

Badri Prasad Madhu — data analyst / application support specialist
(Oracle PL/SQL, SQL, ETL, data warehousing, Python, Power BI), Chennai.

## Licence

MIT — see [LICENSE](LICENSE).
