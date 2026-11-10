import csv
import tempfile
import unittest
from pathlib import Path

from a2_token_cost import analyze, runner
from a2_token_cost.dataset import load_dataset
from a2_token_cost.stats import bootstrap_ci, summarize
from a2_token_cost.tokens import CacheSuspected, TokenMeter, cost_usd
from tests.fakes import FakeTokenBackend, reply


class CostTests(unittest.TestCase):
    def test_cost_arithmetic(self):
        self.assertAlmostEqual(cost_usd(1_000_000, 0), 0.15)
        self.assertAlmostEqual(cost_usd(0, 1_000_000), 0.60)
        self.assertAlmostEqual(cost_usd(1000, 500), 0.00015 + 0.0003)


class MeterTests(unittest.TestCase):
    def test_baseline_measured_once_and_net_counts(self):
        b = FakeTokenBackend()
        m = TokenMeter(b, "m")
        self.assertEqual(m.baseline(), 21)      # 20 overhead + 1 token for "."
        self.assertEqual(m.baseline(), 21)
        self.assertEqual(b.chats, 1)

    def test_fresh_state_unloads_before_every_call(self):
        b = FakeTokenBackend()
        m = TokenMeter(b, "m", fresh=True)
        first = m.measure("hello world")
        second = m.measure("hello world")       # identical prompt: would hit the cache without the unload
        self.assertEqual(first.input_tokens, second.input_tokens)
        self.assertEqual(first.cache_retries + second.cache_retries, 0)
        self.assertGreaterEqual(b.unloads, 3)   # baseline + 2 measurements

    def test_cache_hit_is_detected_and_retried_when_not_fresh(self):
        b = FakeTokenBackend()
        m = TokenMeter(b, "m", fresh=False)
        a = m.measure("same prompt")
        c = m.measure("same prompt")            # second call would report 1 token; must be retried fresh
        self.assertEqual(a.input_tokens, c.input_tokens)
        self.assertEqual(c.cache_retries, 1)

    def test_persistent_cache_problem_raises_instead_of_recording(self):
        class Always:
            def chat(self, *a, **k):
                return reply("x", prompt=1)
            def unload(self, m):
                pass
        m = TokenMeter(Always(), "m")
        m._baseline = 20
        with self.assertRaises(CacheSuspected):
            m.measure("hello")

    def test_latency_excludes_load_time_and_truncation_flag(self):
        class B:
            def chat(self, *a, **k):
                return reply("x", prompt=30, completion=5, total=3.0, load=2.5, done="length")
            def unload(self, m):
                pass
        m = TokenMeter(B(), "m")
        m._baseline = 20
        r = m.measure("hello")
        self.assertAlmostEqual(r.latency_s, 0.5)
        self.assertTrue(r.truncated)

    def test_bangla_costs_more_with_fake_tokenizer(self):
        m = TokenMeter(FakeTokenBackend(), "m")
        self.assertGreater(m.measure("আকাশ নীল কেন").input_tokens, m.measure("Why is sky blue").input_tokens)


class StatsTests(unittest.TestCase):
    def test_summary_and_bootstrap_are_deterministic(self):
        vals = [1.0, 2.0, 3.0, 4.0, 10.0]
        s = summarize(vals)
        self.assertEqual((s["mean"], s["median"], s["min"], s["max"]), (4.0, 3.0, 1.0, 10.0))
        self.assertEqual(bootstrap_ci(vals), bootstrap_ci(vals))
        lo, hi = bootstrap_ci(vals)
        self.assertLessEqual(lo, 4.0)
        self.assertGreaterEqual(hi, 4.0)

    def test_constant_values_have_zero_width_interval(self):
        self.assertEqual(bootstrap_ci([2.0] * 10), (2.0, 2.0))


class DatasetTests(unittest.TestCase):
    def test_dataset_requirements(self):
        rows = load_dataset()
        self.assertEqual(len(rows), 50)
        self.assertEqual([r["id"] for r in rows], list(range(1, 51)))
        self.assertEqual(len({r["category"] for r in rows}), 6)
        for r in rows:
            self.assertTrue(r["english"].strip() and r["bangla"].strip())
            self.assertTrue(any("\u0980" <= ch <= "\u09ff" for ch in r["bangla"]))
            self.assertFalse(any("\u0980" <= ch <= "\u09ff" for ch in r["english"]))
        lengths = [len(r["english"]) for r in rows]
        self.assertGreater(max(lengths), 5 * min(lengths))     # not all the same length
        self.assertGreaterEqual(sum(1 for r in rows if r["category"] == "long"), 5)


class EndToEndTests(unittest.TestCase):
    def test_runner_and_analysis_with_fake_backend(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            results = runner.main(["--out", str(out)], backend=FakeTokenBackend())
            self.assertEqual(len(results), 100)
            with open(out / "results.csv", newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(set(rows[0]), set(runner.COLUMNS))
            self.assertEqual({r["language"] for r in rows}, {"english", "bangla"})
            s = analyze.analyze(out / "results.csv", out, out / "baseline.json")
            self.assertGreater(s["ratio_of_totals"]["input_tokens"], 1.5)
            with open(out / "comparison.csv", newline="", encoding="utf-8") as f:
                comp = list(csv.DictReader(f))
            self.assertEqual(len(comp), 50)
            first = comp[0]
            self.assertAlmostEqual(float(first["input_ratio"]),
                                   int(first["bn_input_tokens"]) / int(first["en_input_tokens"]), places=6)
            for name in ("summary.md", "ratio_chart.svg", "quality_check.csv"):
                self.assertTrue((out / name).exists())
            self.assertIn("<svg", (out / "ratio_chart.svg").read_text())


if __name__ == "__main__":
    unittest.main()
