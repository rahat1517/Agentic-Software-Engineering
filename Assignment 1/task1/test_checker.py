import unittest

from checker import check_answer, failure_type, find_numbers
from questions import QUESTIONS


def make_result(answer, status="ok", tool_calls=None):
    return {"answer": answer, "status": status, "tool_calls": tool_calls or []}


class TestChecker(unittest.TestCase):
    def test_find_numbers_handles_commas(self):
        self.assertEqual(find_numbers("Revenue is 6,045,900.50 taka"), [6045900.5])

    def test_number_answer(self):
        question = {"type": "number"}
        self.assertTrue(check_answer(make_result("The total is 56,200."), question, 56200))
        self.assertTrue(check_answer(make_result("About 61.1%"), question, 61.14))
        self.assertFalse(check_answer(make_result("The total is 50000."), question, 56200))

    def test_text_answer(self):
        question = {"type": "text"}
        self.assertTrue(check_answer(make_result("Electronics earned the most."), question, "Electronics"))
        self.assertFalse(check_answer(make_result("Books earned the most."), question, "Electronics"))

    def test_unanswerable(self):
        question = {"type": "none"}
        self.assertTrue(check_answer(make_result("The database cannot answer this question."), question, ""))
        self.assertFalse(check_answer(make_result("The shipping cost was 500."), question, ""))

    def test_not_ok_status_always_fails(self):
        question = {"type": "number"}
        self.assertFalse(check_answer(make_result("30", status="step_cap"), question, 30))

    def test_failure_types(self):
        number_question = {"type": "number"}
        self.assertEqual(failure_type(make_result("", status="step_cap"), number_question), "stopped: step_cap")
        self.assertEqual(failure_type(make_result("5"), number_question), "answered without calling a tool")

    def test_question_set_is_big_enough(self):
        self.assertGreaterEqual(len(QUESTIONS), 15)
        kinds = [question["kind"] for question in QUESTIONS]
        self.assertGreaterEqual(kinds.count("multi_step"), 2)
        self.assertGreaterEqual(kinds.count("unanswerable"), 2)


if __name__ == "__main__":
    unittest.main()
