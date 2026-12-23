import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dq_check import check_rows, is_null  # noqa: E402


class TestIsNull(unittest.TestCase):
    def test_null_tokens(self):
        for value in [None, "", "  ", "NULL", "n/a", "-"]:
            self.assertTrue(is_null(value), value)

    def test_real_values(self):
        for value in ["0", "Chennai", "2026-01-01"]:
            self.assertFalse(is_null(value), value)


class TestCheckRows(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "customer_id": "1001",
                "email": "asha@example.com",
                "signup_date": "2026-01-05",
                "credit_limit": "50000",
            },
            {
                "customer_id": "1002",
                "email": "",
                "signup_date": "05-01-2026",
                "credit_limit": "abc",
            },
            {
                "customer_id": "1001",
                "email": "asha@example.com",
                "signup_date": "2026-01-05",
                "credit_limit": "50000",
            },
        ]

    def test_finds_issues(self):
        report = check_rows(
            self.rows,
            key_columns=["customer_id"],
            required_columns=["customer_id", "email"],
            date_columns=["signup_date"],
            numeric_columns=["credit_limit"],
        )
        self.assertEqual(report["row_count"], 3)
        self.assertEqual(report["null_counts"]["email"], 1)
        self.assertEqual(report["required_violations"], {"email": [2]})
        self.assertEqual(
            report["duplicate_keys"],
            [{"key": {"customer_id": "1001"}, "count": 2}],
        )
        self.assertEqual(report["duplicate_full_rows"], 1)
        self.assertEqual(report["invalid_dates"], {"signup_date": [2]})
        self.assertEqual(report["invalid_numbers"], {"credit_limit": [2]})
        self.assertFalse(report["passed"])

    def test_clean_data_passes(self):
        report = check_rows(
            [self.rows[0]],
            key_columns=["customer_id"],
            required_columns=["customer_id", "email"],
            date_columns=["signup_date"],
            numeric_columns=["credit_limit"],
        )
        self.assertTrue(report["passed"])
        self.assertEqual(report["issue_count"], 0)

    def test_unknown_column_raises(self):
        with self.assertRaises(ValueError):
            check_rows(self.rows, key_columns=["missing_column"])


if __name__ == "__main__":
    unittest.main()
