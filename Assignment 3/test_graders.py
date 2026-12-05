import unittest

from graders import grade
from tasks import TASKS
from tools import load_notices


class TestGraders(unittest.TestCase):
    def test_date(self):
        task = {"grader": "date", "expected": "2025-12-05"}
        self.assertEqual(grade(task, "completed", "The deadline is 2025-12-05."), (True, "correct date"))
        self.assertEqual(grade(task, "completed", "5 December"), (False, "no date in YYYY-MM-DD format"))
        self.assertEqual(grade(task, "completed", "2025-11-20"), (False, "wrong date: 2025-11-20"))
        self.assertFalse(grade(task, "completed", "2025-12-05 or 2025-12-12")[0])

    def test_no_deadline(self):
        task = {"grader": "no_deadline", "expected": None}
        self.assertTrue(grade(task, "completed", "No deadline is given.")[0])
        self.assertFalse(grade(task, "completed", "The deadline is 2025-12-14.")[0])
        self.assertEqual(grade(task, "completed", "Bring your notebook."),
                         (False, "did not say that there is no deadline"))

    def test_ids(self):
        task = {"grader": "ids", "expected": ["N-002", "N-014"]}
        self.assertTrue(grade(task, "completed", "n-002 and N-014")[0])
        self.assertEqual(grade(task, "completed", "N-002"), (False, "missing IDs: N-014"))
        self.assertEqual(grade(task, "completed", "N-002, N-014, N-020"), (False, "extra IDs: N-020"))

    def test_text(self):
        task = {"grader": "text", "expected": "1500"}
        self.assertTrue(grade(task, "completed", "The lab fee is 1,500 taka.")[0])
        self.assertFalse(grade(task, "completed", "The lab fee is 3000 taka.")[0])

    def test_not_completed_fails(self):
        task = {"grader": "date", "expected": "2025-12-05"}
        self.assertEqual(grade(task, "step_limit", None), (False, "run ended with status step_limit"))

    def test_unknown_grader(self):
        with self.assertRaises(ValueError):
            grade({"grader": "magic"}, "completed", "x")

    def test_twenty_tasks_with_unique_ids(self):
        self.assertEqual(len(TASKS), 20)
        self.assertEqual(len(set(task["id"] for task in TASKS)), 20)

    def test_expected_answers_are_not_in_prompts(self):
        for task in TASKS:
            if task["grader"] == "date":
                self.assertNotIn(task["expected"], task["prompt"])

    def test_expected_ids_exist_in_corpus(self):
        ids = set(notice["id"] for notice in load_notices())
        for task in TASKS:
            if task["grader"] == "ids":
                for notice_id in task["expected"]:
                    self.assertIn(notice_id, ids)


if __name__ == "__main__":
    unittest.main()
