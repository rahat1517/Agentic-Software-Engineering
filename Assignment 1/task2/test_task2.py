import csv
import os
import tempfile
import unittest

import analyze
from runner import load_dataset, run_all
from tokens import cost_usd, count_tokens, make_body, measure


def fake_send(body):
    prompt = body["messages"][1]["content"]
    return {
        "message": {"content": "answer to " + prompt},
        "prompt_eval_count": 20 + len(prompt.encode("utf-8")) // 4,
        "eval_count": 30,
        "total_duration": 2000000000,
        "load_duration": 500000000,
        "done_reason": "stop",
    }


class TestTokens(unittest.TestCase):
    def test_count_tokens_reads_ollama_fields(self):
        self.assertEqual(count_tokens({"prompt_eval_count": 12, "eval_count": 7}), (12, 7))

    def test_count_tokens_missing_fields_are_zero(self):
        self.assertEqual(count_tokens({}), (0, 0))

    def test_cost(self):
        self.assertAlmostEqual(cost_usd(1000000, 0), 0.15)
        self.assertAlmostEqual(cost_usd(0, 1000000), 0.60)
        self.assertAlmostEqual(cost_usd(200, 100), 0.00009)

    def test_same_settings_for_every_prompt(self):
        english = make_body("Hello")
        bangla = make_body("হ্যালো")
        self.assertEqual(english["options"], bangla["options"])
        self.assertEqual(english["messages"][0], bangla["messages"][0])
        self.assertEqual(english["options"]["temperature"], 0)

    def test_measure_with_fake_backend(self):
        result = measure("Hi", send=fake_send)
        self.assertEqual(result["input_tokens"], 20)
        self.assertEqual(result["output_tokens"], 30)
        self.assertEqual(result["latency_s"], 1.5)
        self.assertFalse(result["truncated"])
        self.assertAlmostEqual(result["cost_usd"], cost_usd(20, 30))


class TestDataset(unittest.TestCase):
    def test_dataset_has_50_aligned_pairs(self):
        pairs = load_dataset()
        self.assertEqual(len(pairs), 50)
        self.assertEqual(len(set(pair["id"] for pair in pairs)), 50)
        for pair in pairs:
            self.assertNotEqual(pair["english"].strip(), "")
            self.assertNotEqual(pair["bangla"].strip(), "")

    def test_dataset_has_several_categories(self):
        categories = set(pair["category"] for pair in load_dataset())
        self.assertGreaterEqual(len(categories), 5)


class TestAnalyze(unittest.TestCase):
    def test_bootstrap_of_constant_values(self):
        self.assertEqual(analyze.bootstrap_interval([2.0, 2.0, 2.0]), (2.0, 2.0))

    def test_spread(self):
        values = analyze.spread([1.0, 2.0, 3.0])
        self.assertEqual(values["mean"], 2.0)
        self.assertEqual(values["median"], 2.0)
        self.assertEqual(values["min"], 1.0)
        self.assertEqual(values["max"], 3.0)

    def test_comparison_ratio(self):
        results = [
            {"id": "1", "category": "question", "language": "english", "input_tokens": "10",
             "output_tokens": "20", "cost_usd": "0.1"},
            {"id": "1", "category": "question", "language": "bangla", "input_tokens": "25",
             "output_tokens": "40", "cost_usd": "0.3"},
        ]
        row = analyze.make_comparison(results)[0]
        self.assertEqual(row["input_ratio"], 2.5)
        self.assertEqual(row["output_ratio"], 2.0)
        self.assertEqual(row["cost_ratio"], 3.0)

    def test_full_pipeline_with_fake_backend(self):
        folder = tempfile.mkdtemp()
        pairs = load_dataset()[:12]
        run_all(pairs, send=fake_send, out_folder=folder)
        analyze.main(folder)
        for name in ["results.csv", "comparison.csv", "summary.md", "ratio_chart.svg", "quality_check.csv"]:
            self.assertTrue(os.path.exists(os.path.join(folder, name)), name)
        with open(os.path.join(folder, "results.csv"), encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 24)


if __name__ == "__main__":
    unittest.main()
