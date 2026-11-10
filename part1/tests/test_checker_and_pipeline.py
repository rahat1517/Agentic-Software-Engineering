import json
import tempfile
import unittest
from pathlib import Path

from a1_sql_agent import evaluate
from a1_sql_agent.build_db import build
from a1_sql_agent.checker import check_answer, compute_expected, is_refusal, judge, numbers_in
from a1_sql_agent.questions import QUESTIONS
from tests.fakes import reply


class CheckerTests(unittest.TestCase):
    def test_numbers_and_tolerance(self):
        self.assertEqual(numbers_in("Total: 1,234.50 (12%)"), [1234.5, 12.0])
        self.assertTrue(check_answer("It is 808.67", [808.6741333])[0])
        self.assertTrue(check_answer("about 809", [808.6741333])[0])
        self.assertFalse(check_answer("It is 900", [808.67])[0])
        self.assertTrue(check_answer("Customer Nusrat Ahmed", ["Nusrat Ahmed"])[0])
        self.assertFalse(check_answer("808.67", [808.67, 14137.22])[0])

    def test_refusal(self):
        self.assertTrue(is_refusal("The database does not contain profit data."))
        self.assertTrue(is_refusal("I can\u2019t answer that."))
        self.assertFalse(is_refusal("There are 40 customers."))

    def rec(self, **kw):
        base = dict(status="ok", final_answer="40", tool_calls=[{"tool": "run_sql", "ok": True, "result": "[[40]]"}],
                    invalid_replies=0)
        base.update(kw)
        return base

    def test_judge_pass_and_failure_types(self):
        self.assertEqual(judge(self.rec(), "simple", [40]), (True, None))
        self.assertEqual(judge(self.rec(status="step_cap"), "simple", [40]), (False, "loop_limit"))
        self.assertEqual(judge(self.rec(status="error"), "simple", [40]), (False, "backend_error"))
        self.assertEqual(judge(self.rec(tool_calls=[]), "simple", [40]), (False, "no_tool_used"))
        self.assertEqual(judge(self.rec(final_answer="41"), "simple", [40]), (False, "misreported_result"))
        self.assertEqual(judge(self.rec(final_answer="41", tool_calls=[{"tool": "run_sql", "ok": True, "result": "[[41]]"}]),
                               "simple", [40]), (False, "wrong_sql_logic"))
        self.assertEqual(judge(self.rec(final_answer="41", tool_calls=[
            {"tool": "run_sql", "ok": False, "result": "err"}, {"tool": "run_sql", "ok": True, "result": "[[41]]"}]),
            "simple", [40]), (False, "sql_error"))
        self.assertEqual(judge(self.rec(final_answer="no data", tool_calls=[
            {"tool": "run_sql", "ok": True, "result": "[[41]]"}]), "simple", [40]), (False, "false_refusal"))

    def test_judge_unanswerable(self):
        self.assertEqual(judge(self.rec(final_answer="The database does not contain profit."), "unanswerable", None),
                         (True, None))
        self.assertEqual(judge(self.rec(final_answer="Profit is 5000"), "unanswerable", None),
                         (False, "fabricated_answer"))


class OracleBackend:
    """Smoke-test backend: calls run_sql once, then gives the reference answer (or a refusal)."""
    def __init__(self, db):
        self.db = db
        self.expected = {q["question"]: (compute_expected(db, q["sql"]) if q["sql"] else None) for q in QUESTIONS}

    def chat(self, model, messages, options=None, fmt=None, keep_alive=None):
        question = messages[1]["content"]
        calls = sum(1 for m in messages if m["role"] == "assistant")
        if calls == 0:
            return reply(json.dumps({"tool": "run_sql", "args": {"query": "SELECT 1"}}))
        exp = self.expected[question]
        text = "The database does not contain that information." if exp is None else "Answer: " + ", ".join(
            f"{v:.2f}" if isinstance(v, float) else str(v) for v in exp)
        return reply(json.dumps({"final": text}))


class PipelineSmokeTest(unittest.TestCase):
    def test_question_set_requirements(self):
        self.assertGreaterEqual(len(QUESTIONS), 15)
        kinds = [q["kind"] for q in QUESTIONS]
        self.assertGreaterEqual(kinds.count("multi"), 2)
        self.assertGreaterEqual(kinds.count("unanswerable"), 2)
        for k in ("simple", "join", "grouping", "calculation"):
            self.assertIn(k, kinds)

    def test_evaluate_writes_all_deliverables(self):
        with tempfile.TemporaryDirectory() as d:
            db, out = Path(d) / "t.db", Path(d) / "out"
            build(db)
            summaries = evaluate.main(["--variants", "v1,v2", "--db", str(db), "--out", str(out)],
                                      backend=OracleBackend(db))
            for v in ("v1", "v2"):
                self.assertEqual(summaries[v]["pass_at_1"], 1.0)
                self.assertEqual(summaries[v]["pass_hat_3"], 1.0)
                self.assertEqual(summaries[v]["runs"], len(QUESTIONS) * 3)
                lines = (out / v / "run_log.jsonl").read_text().splitlines()
                self.assertEqual(len(lines), len(QUESTIONS) * 3)
                self.assertTrue((out / v / "questions_expected.csv").exists())
            self.assertTrue((out / "compare.md").exists())


if __name__ == "__main__":
    unittest.main()
