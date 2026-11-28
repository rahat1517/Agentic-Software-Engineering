import json
import os
import tempfile
import unittest

from agent import parse_reply, run_agent
from build_db import build_database


class FakeModel:
    def __init__(self, replies, tokens=100):
        self.replies = replies
        self.tokens = tokens
        self.seen = []

    def __call__(self, messages):
        self.seen.append(list(messages))
        if len(self.replies) > 1:
            text = self.replies.pop(0)
        else:
            text = self.replies[0]
        return {"text": text, "input_tokens": self.tokens, "output_tokens": 10}


class TestAgent(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "test.db")
        build_database(self.path)

    def test_tool_then_final_is_ok(self):
        model = FakeModel([
            json.dumps({"tool": "run_sql", "args": {"sql": "SELECT COUNT(*) FROM customers"}}),
            json.dumps({"final": "There are 30 customers."}),
        ])
        result = run_agent("How many customers?", model=model, db_path=self.path)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["answer"], "There are 30 customers.")
        self.assertEqual(len(result["tool_calls"]), 1)
        self.assertEqual(result["tool_calls"][0]["result"]["rows"], [[30]])
        self.assertEqual(result["sql_written"], ["SELECT COUNT(*) FROM customers"])

    def test_tool_result_is_sent_back_to_model(self):
        model = FakeModel([
            json.dumps({"tool": "run_sql", "args": {"sql": "SELECT COUNT(*) FROM customers"}}),
            json.dumps({"final": "30"}),
        ])
        run_agent("How many customers?", model=model, db_path=self.path)
        last_message = model.seen[1][-1]["content"]
        self.assertIn("TOOL RESULT", last_message)
        self.assertIn("30", last_message)

    def test_sql_error_is_sent_back_so_model_can_retry(self):
        model = FakeModel([
            json.dumps({"tool": "run_sql", "args": {"sql": "SELECT age FROM customers"}}),
            json.dumps({"tool": "run_sql", "args": {"sql": "SELECT COUNT(*) FROM customers"}}),
            json.dumps({"final": "30"}),
        ])
        result = run_agent("How many customers?", model=model, db_path=self.path)
        self.assertIn("no such column", model.seen[1][-1]["content"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["tool_calls"]), 2)

    def test_step_cap(self):
        model = FakeModel([json.dumps({"tool": "get_schema", "args": {}})])
        result = run_agent("Loop forever", model=model, db_path=self.path, max_steps=3)
        self.assertEqual(result["status"], "step_cap")
        self.assertEqual(result["steps"], 3)

    def test_token_budget(self):
        model = FakeModel([json.dumps({"tool": "get_schema", "args": {}})], tokens=5000)
        result = run_agent("Use many tokens", model=model, db_path=self.path, max_steps=10, token_budget=12000)
        self.assertEqual(result["status"], "budget")
        self.assertEqual(result["steps"], 3)

    def test_model_failure_gives_error_status(self):
        def broken_model(messages):
            raise ConnectionError("Ollama is not running")
        result = run_agent("Anything", model=broken_model, db_path=self.path)
        self.assertEqual(result["status"], "error")

    def test_bad_json_gets_a_second_chance(self):
        model = FakeModel(["this is not json", json.dumps({"final": "done"})])
        result = run_agent("Anything", model=model, db_path=self.path)
        self.assertEqual(result["status"], "ok")
        self.assertIn("not valid JSON", model.seen[1][-1]["content"])

    def test_parse_reply_finds_json_inside_text(self):
        self.assertEqual(parse_reply('Sure: {"final": "5"}'), {"final": "5"})
        self.assertIsNone(parse_reply("no json here"))


if __name__ == "__main__":
    unittest.main()
