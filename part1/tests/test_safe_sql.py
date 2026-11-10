import sqlite3
import tempfile
import unittest
from pathlib import Path

from a1_sql_agent.build_db import build
from a1_sql_agent.safe_sql import SqlRejected, execute_sql, validate


class SafeSqlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.db = Path(cls.dir.name) / "t.db"
        build(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def count(self, table):
        con = sqlite3.connect(self.db)
        try:
            return con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        finally:
            con.close()

    def test_accepts_select(self):
        r = execute_sql(self.db, "SELECT COUNT(*) FROM customers")
        self.assertTrue(r["ok"])
        self.assertEqual(r["rows"], [[40]])

    def test_accepts_trailing_semicolon_and_cte(self):
        self.assertTrue(execute_sql(self.db, "SELECT 1;")["ok"])
        self.assertTrue(execute_sql(self.db, "WITH t AS (SELECT 1 AS a) SELECT a FROM t")["ok"])

    def test_rejects_every_write_statement(self):
        for sql in ["DROP TABLE customers", "DELETE FROM customers", "UPDATE customers SET name='x'",
                    "INSERT INTO customers VALUES (99,'a','b','c')", "CREATE TABLE x(a)", "ALTER TABLE customers ADD z",
                    "PRAGMA writable_schema=1", "ATTACH DATABASE 'x.db' AS x", "REPLACE INTO customers VALUES (1,'a','b','c')"]:
            r = execute_sql(self.db, sql)
            self.assertFalse(r["ok"], sql)
            self.assertIn("Rejected", r["error"], sql)
        self.assertEqual(self.count("customers"), 40)

    def test_rejects_multiple_statements(self):
        r = execute_sql(self.db, "SELECT 1; DROP TABLE customers")
        self.assertFalse(r["ok"])
        self.assertEqual(self.count("customers"), 40)

    def test_rejects_write_hidden_in_cte_and_comments(self):
        self.assertFalse(execute_sql(self.db, "WITH t AS (SELECT 1) DELETE FROM customers")["ok"])
        self.assertFalse(execute_sql(self.db, "SELECT 1 -- hi")["ok"])
        self.assertFalse(execute_sql(self.db, "SELECT 1 /* hi */")["ok"])

    def test_semicolon_and_keywords_inside_string_literal_are_fine(self):
        r = execute_sql(self.db, "SELECT 'a;b DROP' AS s")
        self.assertTrue(r["ok"])
        self.assertEqual(r["rows"], [["a;b DROP"]])

    def test_empty_and_non_string(self):
        for bad in ["", "   ", None, 42]:
            self.assertFalse(execute_sql(self.db, bad)["ok"])

    def test_row_limit(self):
        r = execute_sql(self.db, "SELECT * FROM order_items", max_rows=10)
        self.assertEqual(len(r["rows"]), 10)
        self.assertTrue(r["truncated"])
        r2 = execute_sql(self.db, "SELECT * FROM customers", max_rows=100)
        self.assertFalse(r2["truncated"])

    def test_sql_error_text_is_returned(self):
        r = execute_sql(self.db, "SELECT nope FROM customers")
        self.assertFalse(r["ok"])
        self.assertIn("no such column", r["error"])

    def test_database_is_opened_read_only_even_if_validator_is_bypassed(self):
        from a1_sql_agent.safe_sql import connect_readonly
        con = connect_readonly(self.db)
        with self.assertRaises(sqlite3.OperationalError):
            con.execute("DELETE FROM customers")
        con.close()
        self.assertEqual(self.count("customers"), 40)

    def test_runaway_query_is_stopped(self):
        r = execute_sql(self.db, "SELECT COUNT(*) FROM order_items a, order_items b, order_items c, order_items d")
        self.assertFalse(r["ok"])

    def test_validate_returns_clean_query(self):
        self.assertEqual(validate("  SELECT 1 ;  "), "SELECT 1")
        with self.assertRaises(SqlRejected):
            validate("SELECT 'oops")


if __name__ == "__main__":
    unittest.main()
