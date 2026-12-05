import unittest

from tools import describe_tools, load_notices, make_tools


class TestTools(unittest.TestCase):
    def setUp(self):
        self.notices = load_notices()
        self.tools = make_tools(self.notices)

    def call(self, name, **args):
        return self.tools[name]["function"](**args)

    def test_corpus_has_50_notices(self):
        self.assertEqual(len(self.notices), 50)
        self.assertEqual(len(set(notice["id"] for notice in self.notices)), 50)

    def test_three_tools(self):
        self.assertEqual(sorted(self.tools), ["get_notice", "list_notices", "search_notices"])

    def test_search_finds_notice(self):
        result = self.call("search_notices", query="blood donation")
        self.assertTrue(result["ok"])
        self.assertEqual(result["results"], [{"id": "N-020", "title": "Blood donation camp"}])

    def test_search_with_no_match(self):
        self.assertEqual(self.call("search_notices", query="swimming pool")["results"], [])

    def test_empty_search_returns_nothing(self):
        self.assertEqual(self.call("search_notices", query="   ")["results"], [])

    def test_search_is_bounded(self):
        self.assertLessEqual(len(self.call("search_notices", query="the")["results"]), 10)

    def test_get_notice(self):
        result = self.call("get_notice", notice_id="N-042")
        self.assertTrue(result["ok"])
        self.assertEqual(result["title"], "Lab fee payment")
        self.assertIn("18 December 2025", result["text"])

    def test_missing_notice_is_structured_error(self):
        result = self.call("get_notice", notice_id="N-999")
        self.assertEqual(result, {"ok": False, "error": "notice_not_found", "message": "No notice has the ID N-999."})

    def test_list_notices_with_limit(self):
        result = self.call("list_notices", limit=3)
        self.assertEqual([row["id"] for row in result["results"]], ["N-001", "N-002", "N-003"])

    def test_list_notices_limit_is_bounded(self):
        self.assertEqual(len(self.call("list_notices", limit=500)["results"]), 20)
        self.assertEqual(len(self.call("list_notices", limit=0)["results"]), 1)

    def test_list_notices_by_category(self):
        result = self.call("list_notices", limit=20, category="holiday")
        self.assertEqual([row["id"] for row in result["results"]], ["N-002", "N-014", "N-023", "N-034", "N-044"])

    def test_describe_tools(self):
        text = describe_tools(self.tools)
        self.assertIn("limit (integer, required)", text)
        self.assertIn("category (string, optional)", text)


if __name__ == "__main__":
    unittest.main()
