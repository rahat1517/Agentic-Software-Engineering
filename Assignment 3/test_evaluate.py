import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import evaluate
import lm
from tasks import TASKS


def correct_answer(task):
    if task["grader"] == "date":
        return task["expected"]
    if task["grader"] == "no_deadline":
        return "No deadline is given."
    if task["grader"] == "ids":
        return ", ".join(task["expected"])
    return task["expected"]


def oracle_model(messages):
    prompt = messages[1]["content"]
    task = [task for task in TASKS if task["prompt"] == prompt][0]
    if len(messages) == 2:
        text = json.dumps({"tool": "search_notices", "args": {"query": "notice"}})
    else:
        text = json.dumps({"final": correct_answer(task)})
    return {"text": text, "input_tokens": 100, "output_tokens": 20}


def wrong_model(messages):
    return {"text": json.dumps({"final": "I do not know"}), "input_tokens": None, "output_tokens": None}


def run_quietly(model):
    folder = tempfile.mkdtemp()
    with redirect_stdout(io.StringIO()):
        summary = evaluate.main(model=model, model_name="fake", folder=folder)
    return folder, summary


class TestEvaluate(unittest.TestCase):
    def test_all_pass(self):
        folder, summary = run_quietly(oracle_model)
        self.assertEqual(summary["runs"], 60)
        self.assertEqual(summary["metrics"], {"pass_at_3": 1.0, "pass_pow_3": 1.0, "per_trial_pass_rate": 1.0})
        self.assertAlmostEqual(summary["total_cost_usd"], 60 * 2 * lm.cost_usd(100, 20))
        with open(os.path.join(folder, "runs.jsonl"), encoding="utf-8") as file:
            records = [json.loads(line) for line in file]
        self.assertEqual(len(records), 60)
        self.assertEqual(len(set(record["run_id"] for record in records)), 60)
        with open(os.path.join(folder, "summary.md"), encoding="utf-8") as file:
            self.assertIn("No failures.", file.read())

    def test_all_fail(self):
        folder, summary = run_quietly(wrong_model)
        self.assertEqual(summary["metrics"]["pass_at_3"], 0)
        self.assertIsNone(summary["total_cost_usd"])
        self.assertEqual(sum(summary["failure_reasons"].values()), 60)
        with open(os.path.join(folder, "summary.md"), encoding="utf-8") as file:
            self.assertIn("no date in YYYY-MM-DD format", file.read())

    def test_metrics_example_from_assignment(self):
        records = [
            {"task_id": "A", "passed": True}, {"task_id": "A", "passed": False}, {"task_id": "A", "passed": True},
            {"task_id": "B", "passed": True}, {"task_id": "B", "passed": True}, {"task_id": "B", "passed": True},
        ]
        metrics = evaluate.compute_metrics(records)
        self.assertEqual(metrics, {"pass_at_3": 1.0, "pass_pow_3": 0.5, "per_trial_pass_rate": 0.833})

    def test_p95(self):
        self.assertEqual(evaluate.p95(list(range(1, 101))), 95)
        self.assertEqual(evaluate.p95([7]), 7)

    def test_corpus_version_is_stable(self):
        self.assertEqual(evaluate.corpus_version(), evaluate.corpus_version())
        self.assertEqual(len(evaluate.corpus_version()), 12)


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps(self.data).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestLm(unittest.TestCase):
    def test_ollama_model_reads_counts(self):
        data = {"message": {"content": "{\"final\": \"x\"}"}, "prompt_eval_count": 50, "eval_count": 7}
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(data)) as fake:
            reply = lm.ollama_model([{"role": "user", "content": "hi"}])
        body = json.loads(fake.call_args[0][0].data.decode("utf-8"))
        self.assertEqual(body["format"], "json")
        self.assertEqual(body["model"], lm.MODEL)
        self.assertEqual(reply, {"text": "{\"final\": \"x\"}", "input_tokens": 50, "output_tokens": 7})

    def test_missing_counts_are_none(self):
        data = {"message": {"content": "x"}}
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(data)):
            reply = lm.ollama_model([])
        self.assertIsNone(reply["input_tokens"])
        self.assertIsNone(lm.cost_usd(None, 5))

    def test_cost(self):
        self.assertAlmostEqual(lm.cost_usd(1000000, 1000000), 0.75)


if __name__ == "__main__":
    unittest.main()
