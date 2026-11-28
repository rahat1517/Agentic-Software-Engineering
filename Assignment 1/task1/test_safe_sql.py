import os
import sqlite3
import tempfile
import unittest

from build_db import build_database
from safe_sql import run_select


class TestSafeSql(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "test.db")
        build_database(self.path)

    def count_customers(self):
        conn = sqlite3.connect(self.path)
        count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        conn.close()
        return count

    def test_select_works(self):
        result = run_select("SELECT COUNT(*) FROM customers", self.path)
        self.assertTrue(result["ok"])
        self.assertEqual(result["rows"], [[30]])

    def test_with_select_works(self):
        result = run_select("WITH c AS (SELECT * FROM customers) SELECT COUNT(*) FROM c", self.path)
        self.assertTrue(result["ok"])

    def test_dangerous_statements_are_rejected(self):
        bad_queries = [
            "DROP TABLE customers",
            "DELETE FROM customers",
            "UPDATE customers SET city = 'X'",
            "INSERT INTO customers VALUES (99, 'A', 'B', '2024-01-01')",
            "CREATE TABLE hack (id INTEGER)",
            "ALTER TABLE customers ADD COLUMN age INTEGER",
            "PRAGMA table_info(customers)",
            "ATTACH DATABASE 'other.db' AS other",
        ]
        for query in bad_queries:
            result = run_select(query, self.path)
            self.assertFalse(result["ok"], query)
        self.assertEqual(self.count_customers(), 30)

    def test_two_statements_are_rejected(self):
        result = run_select("SELECT 1; DROP TABLE customers", self.path)
        self.assertFalse(result["ok"])
        self.assertIn("one statement", result["error"])
        self.assertEqual(self.count_customers(), 30)

    def test_hidden_delete_inside_with_is_rejected(self):
        result = run_select("WITH x AS (SELECT 1) DELETE FROM customers", self.path)
        self.assertFalse(result["ok"])
        self.assertEqual(self.count_customers(), 30)

    def test_row_limit(self):
        result = run_select("SELECT * FROM order_items", self.path, row_limit=10)
        self.assertEqual(len(result["rows"]), 10)
        self.assertTrue(result["truncated"])

    def test_wrong_sql_returns_error_text(self):
        result = run_select("SELECT age FROM customers", self.path)
        self.assertFalse(result["ok"])
        self.assertIn("no such column", result["error"])


if __name__ == "__main__":
    unittest.main()
