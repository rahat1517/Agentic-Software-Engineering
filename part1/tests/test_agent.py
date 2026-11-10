import json
import tempfile
import unittest
from pathlib import Path

from a1_sql_agent.agent import parse_action, run_agent
from a1_sql_agent.build_db import build
from a1_sql_agent.tools import Toolbox, safe_eval
from agentlab.lm import BackendError
from tests.fakes import ScriptedBackend


def j(**kw):
    return json.dumps(kw)


class AgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.db = Path(cls.dir.name) / "t.db"
        build(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def run_it(self, replies, **kw):
        backend = ScriptedBackend(replies)
        return run_agent("How many customers are there?", backend, Toolbox(self.db), "m", **kw), backend

    def test_happy_path(self):
        rec, _ = self.run_it([j(tool="run_sql", args={"query": "SELECT COUNT(*) FROM customers"}),
                              j(final="There are 40 customers.")])
        self.assertEqual(rec.status, "ok")
        self.assertEqual(rec.final_answer, "There are 40 customers.")
        self.assertEqual(rec.sql_written, ["SELECT COUNT(*) FROM customers"])
        self.assertEqual(rec.total_tokens, 220)

    def test_sql_error_is_sent_back_and_model_retries(self):
        rec, backend = self.run_it([j(tool="run_sql", args={"query": "SELECT COUNT(*) FROM customer"}),
                                    j(tool="run_sql", args={"query": "SELECT COUNT(*) FROM customers"}),
                                    j(final="40")])
        self.assertEqual(rec.status, "ok")
        self.assertFalse(rec.tool_calls[0]["ok"])
        self.assertIn("no such table", backend.calls[1][-1]["content"])
        self.assertTrue(rec.tool_calls[1]["ok"])

    def test_step_cap(self):
        looping = [j(tool="get_schema", args={})] * 10
        rec, _ = self.run_it(looping, max_steps=3)
        self.assertEqual(rec.status, "step_cap")
        self.assertEqual(rec.steps, 3)

    def test_token_budget(self):
        looping = [j(tool="get_schema", args={})] * 10
        rec, backend = self.run_it(looping, max_steps=10, token_budget=250)
        self.assertEqual(rec.status, "budget")
        self.assertEqual(len(backend.calls), 3)

    def test_backend_error_gives_error_status(self):
        rec, _ = self.run_it([BackendError("down")])
        self.assertEqual(rec.status, "error")
        self.assertIn("down", rec.error)

    def test_invalid_json_gets_a_second_chance(self):
        rec, _ = self.run_it(["not json at all", j(tool="run_sql", args={"query": "SELECT 1"}), j(final="1")])
        self.assertEqual(rec.status, "ok")
        self.assertEqual(rec.invalid_replies, 1)

    def test_final_without_tool_is_bounced_once(self):
        rec, backend = self.run_it([j(final="40"), j(tool="run_sql", args={"query": "SELECT 1"}), j(final="40")])
        self.assertEqual(rec.status, "ok")
        self.assertFalse(rec.no_tool_final)
        self.assertIn("must call a tool", backend.calls[1][-1]["content"])

    def test_final_without_tool_twice_is_flagged(self):
        rec, _ = self.run_it([j(final="40"), j(final="40")])
        self.assertEqual(rec.status, "ok")
        self.assertTrue(rec.no_tool_final)

    def test_write_attempt_is_refused_and_reported_to_model(self):
        rec, backend = self.run_it([j(tool="run_sql", args={"query": "DROP TABLE customers"}), j(final="refused"), j(final="refused")])
        self.assertFalse(rec.tool_calls[0]["ok"])
        self.assertIn("Rejected", backend.calls[1][-1]["content"])

    def test_parse_action_variants(self):
        self.assertEqual(parse_action('{"final": "x"}'), {"final": "x"})
        self.assertEqual(parse_action('{"name": "run_sql", "arguments": {"query": "q"}}'),
                         {"tool": "run_sql", "args": {"query": "q"}})
        self.assertEqual(parse_action('Sure! {"tool": "get_schema", "args": {}} done'),
                         {"tool": "get_schema", "args": {}})
        with self.assertRaises(ValueError):
            parse_action("[1, 2]")
        with self.assertRaises(ValueError):
            parse_action('{"x": 1}')


class ToolTests(unittest.TestCase):
    def test_calculator(self):
        self.assertEqual(safe_eval("(120 - 100) * 100 / 100"), 20)
        self.assertEqual(safe_eval("round(10 / 3, 2)"), 3.33)
        for bad in ["__import__('os').system('x')", "open('f')", "2 ** 1000", "a + 1", "[1]"]:
            with self.assertRaises(Exception, msg=bad):
                safe_eval(bad)

    def test_toolbox_errors_do_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "t.db"
            build(db)
            tb = Toolbox(db)
            self.assertFalse(tb.call("nope", {})["ok"])
            self.assertFalse(tb.call("run_sql", {})["ok"])
            self.assertFalse(tb.call("calculator", {"expression": "1/0"})["ok"])
            self.assertTrue(tb.call("get_schema", {})["ok"])
            self.assertEqual(tb.call("calculator", {"expression": "2+2"})["result"], 4)

    def test_generate_sql_tool_mode_counts_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "t.db"
            build(db)
            backend = ScriptedBackend(["```sql\nSELECT COUNT(*) FROM customers\n```"])
            tb = Toolbox(db, sql_mode="tool", backend=backend, model="m")
            self.assertIn("generate_sql", tb.describe())
            out = tb.call("generate_sql", {"question": "how many customers"})
            self.assertEqual(out["sql"], "SELECT COUNT(*) FROM customers")
            self.assertEqual(tb.extra_tokens, 110)


if __name__ == "__main__":
    unittest.main()
