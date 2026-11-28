import os
import sqlite3
import tempfile
import unittest

from build_db import build_database


class TestBuildDatabase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "test.db")
        build_database(self.path)

    def test_has_four_tables(self):
        conn = sqlite3.connect(self.path)
        names = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        conn.close()
        self.assertEqual(sorted(names), ["customers", "order_items", "orders", "products"])

    def test_biggest_table_has_at_least_100_rows(self):
        conn = sqlite3.connect(self.path)
        count = conn.execute("SELECT COUNT(*) FROM order_items").fetchone()[0]
        conn.close()
        self.assertGreaterEqual(count, 100)

    def test_every_order_has_a_real_customer(self):
        conn = sqlite3.connect(self.path)
        missing = conn.execute("SELECT COUNT(*) FROM orders WHERE customer_id NOT IN (SELECT id FROM customers)")
        self.assertEqual(missing.fetchone()[0], 0)
        conn.close()

    def test_same_seed_gives_same_data(self):
        second_path = os.path.join(self.folder, "second.db")
        build_database(second_path)
        first_conn = sqlite3.connect(self.path)
        second_conn = sqlite3.connect(second_path)
        first = first_conn.execute("SELECT * FROM order_items").fetchall()
        second = second_conn.execute("SELECT * FROM order_items").fetchall()
        first_conn.close()
        second_conn.close()
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
