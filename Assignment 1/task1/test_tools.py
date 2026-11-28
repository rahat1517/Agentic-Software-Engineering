import os
import tempfile
import unittest

from build_db import build_database
from tools import get_schema, run_tool


class TestTools(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "test.db")
        build_database(self.path)

    def test_schema_has_all_tables(self):
        schema = get_schema(self.path)
        for table in ["customers", "products", "orders", "order_items"]:
            self.assertIn(table, schema)

    def test_run_tool_runs_sql(self):
        result = run_tool("run_sql", {"sql": "SELECT COUNT(*) FROM products"}, self.path)
        self.assertEqual(result["rows"], [[20]])

    def test_unknown_tool(self):
        result = run_tool("magic", {}, self.path)
        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
