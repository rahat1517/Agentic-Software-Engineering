import json
import os
import tempfile
import unittest

import lm
from extract import grammar_format, load_jsonl, run_all
from score import count_correct_fields, score_run, summarize
from validate import check_output, load_schema, parse_json, validate


def fake_send(body):
    if "format" in body:
        text = json.dumps({"title": "CSE-301 midterm exam", "category": "exam", "date": "2025-12-12"})
    else:
        text = "Here is the JSON: {\"title\": \"x\", \"category\": \"party\", \"date\": \"2025-12-12\"}"
    return {"message": {"content": text}, "prompt_eval_count": 100, "eval_count": 20}


class TestValidate(unittest.TestCase):
    def setUp(self):
        self.schema = load_schema()

    def test_schema_has_version(self):
        self.assertEqual(self.schema["schema_version"], 1)

    def test_good_output_is_valid(self):
        data, errors = check_output('{"title": "A", "category": "exam", "date": "2025-12-12"}', self.schema)
        self.assertEqual(errors, [])

    def test_missing_required_field(self):
        errors = validate({"title": "A", "category": "exam"}, self.schema)
        self.assertIn("missing required field: date", errors)

    def test_wrong_type(self):
        errors = validate({"title": 5, "category": "exam", "date": "2025-12-12"}, self.schema)
        self.assertIn("title should be string", errors)

    def test_wrong_enum_value(self):
        errors = validate({"title": "A", "category": "party", "date": "2025-12-12"}, self.schema)
        self.assertEqual(len(errors), 1)

    def test_not_json(self):
        data, errors = check_output("sorry I cannot", self.schema)
        self.assertIsNone(data)
        self.assertEqual(errors, ["output is not valid JSON"])

    def test_parse_json_inside_text(self):
        self.assertEqual(parse_json('```json\n{"a": 1}\n```'), {"a": 1})

    def test_grammar_format_drops_version(self):
        self.assertNotIn("schema_version", grammar_format(self.schema))
        self.assertIn("properties", grammar_format(self.schema))


class TestLedger(unittest.TestCase):
    def test_cost(self):
        self.assertAlmostEqual(lm.cost_usd(1000000, 1000000), 0.75)

    def test_every_call_is_written_to_ledger(self):
        path = os.path.join(tempfile.mkdtemp(), "ledger.csv")
        lm.chat([{"role": "user", "content": "hi"}], "test", {}, send=fake_send, ledger_path=path)
        lm.chat([{"role": "user", "content": "hi"}], "test", {}, send=fake_send, ledger_path=path)
        with open(path, encoding="utf-8") as file:
            lines = file.read().strip().split("\n")
        self.assertEqual(len(lines), 3)


class TestScore(unittest.TestCase):
    def test_count_correct_fields(self):
        key = {"title": "A", "category": "exam", "date": "2025-12-12", "department": None, "location": None}
        parsed = {"title": "a ", "category": "exam", "date": "2025-12-13"}
        self.assertEqual(count_correct_fields(parsed, key), 4)
        self.assertEqual(count_correct_fields(None, key), 0)

    def test_score_run(self):
        key = [{"id": 1, "title": "A", "category": "exam", "date": "d", "department": None, "location": None}]
        results = [{"id": 1, "valid": False, "parsed": None, "cost_usd": 0.5}]
        score = score_run(results, key)
        self.assertEqual(score["invalid_rate"], 1.0)
        self.assertEqual(score["field_accuracy"], 0.0)

    def test_answer_key_matches_notices(self):
        notice_ids = [row["id"] for row in load_jsonl("notices.jsonl")]
        key_ids = [row["id"] for row in load_jsonl("answer_key.jsonl")]
        self.assertEqual(notice_ids, key_ids)


class TestFullRun(unittest.TestCase):
    def test_pipeline_with_fake_model(self):
        folder = tempfile.mkdtemp()
        notices = load_jsonl("notices.jsonl")
        results = run_all(notices, load_schema(), send=fake_send, folder=folder)
        self.assertEqual(len(results), len(notices) * 2 * 3)
        summary = summarize(folder)
        self.assertEqual(summary["grammar"]["invalid_rate"]["mean"], 0)
        self.assertEqual(summary["prompt_only"]["invalid_rate"]["mean"], 1)
        with open(os.path.join(folder, "ledger.csv"), encoding="utf-8") as file:
            self.assertEqual(len(file.read().strip().split("\n")), len(results) + 1)


if __name__ == "__main__":
    unittest.main()
