import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from a1_sql_agent.build_db import build


def dump_hash(path):
    con = sqlite3.connect(path)
    try:
        return hashlib.sha256("\n".join(con.iterdump()).encode()).hexdigest()
    finally:
        con.close()


class BuildDbTests(unittest.TestCase):
    def test_same_seed_same_data_and_size_requirements(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.db", Path(d) / "b.db"
            counts = build(a)
            build(b)
            self.assertEqual(dump_hash(a), dump_hash(b))
            self.assertGreaterEqual(len(counts), 3)
            self.assertGreaterEqual(max(counts.values()), 100)

    def test_different_seed_different_data(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.db", Path(d) / "b.db"
            build(a, seed=1)
            build(b, seed=2)
            self.assertNotEqual(dump_hash(a), dump_hash(b))

    def test_foreign_keys_are_consistent(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.db"
            build(p)
            con = sqlite3.connect(p)
            bad = con.execute("SELECT COUNT(*) FROM order_items oi LEFT JOIN orders o ON o.id = oi.order_id "
                              "WHERE o.id IS NULL").fetchone()[0]
            con.close()
            self.assertEqual(bad, 0)


if __name__ == "__main__":
    unittest.main()
