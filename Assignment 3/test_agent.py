import copy
import json
import unittest

from loop import check_args, parse_reply, run_agent


class ScriptedModel:
    def __init__(self, replies, input_tokens=10, output_tokens=5):
        self.replies = list(replies)
        self.requests = []
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens

    def __call__(self, messages):
        self.requests.append(copy.deepcopy(messages))
        text = self.replies.pop(0)
        return {"text": text, "input_tokens": self.input_tokens, "output_tokens": self.output_tokens}


def tool_call(name, args):
    return json.dumps({"tool": name, "args": args})


def final(answer):
    return json.dumps({"final": answer})


class FakeLookup:
    def __init__(self, fail_first=False):
        self.fail_first = fail_first
        self.executions = []

    def __call__(self, notice_id):
        self.executions.append({"notice_id": notice_id})
        if self.fail_first and len(self.executions) == 1:
            raise TimeoutError("lookup took too long")
        return {"ok": True, "id": notice_id, "text": "Pay the lab fee by 18 December 2025."}


def make_fake_tools(lookup):
    return {"get_notice": {"function": lookup, "args": {"notice_id": "string"}, "required": ["notice_id"],
                           "description": "Get one notice."}}


class TestRequiredCases(unittest.TestCase):
    def test_malformed_reply(self):
        lookup = FakeLookup()
        model = ScriptedModel([tool_call("get_notice", {})])
        result = run_agent("What is the deadline?", model, make_fake_tools(lookup))
        self.assertEqual(result["status"], "malformed_reply")
        self.assertEqual(lookup.executions, [])
        self.assertEqual(result["tool_calls"], 0)
        self.assertEqual(result["steps"], 1)
        self.assertIn("missing required argument: notice_id", result["trace"][0]["error"])

    def test_tool_exception(self):
        lookup = FakeLookup(fail_first=True)
        model = ScriptedModel([
            tool_call("get_notice", {"notice_id": "N-042"}),
            tool_call("get_notice", {"notice_id": "N-042"}),
            final("2025-12-18"),
        ])
        result = run_agent("What is the deadline in N-042?", model, make_fake_tools(lookup))
        self.assertIn("timeout", model.requests[1][-1]["content"])
        self.assertIn("call_1", model.requests[1][-1]["content"])
        self.assertIn("Pay the lab fee by 18 December 2025.", model.requests[2][-1]["content"])
        self.assertIn("call_2", model.requests[2][-1]["content"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["final_answer"], "2025-12-18")
        self.assertEqual(result["tool_calls"], 2)
        self.assertEqual(result["steps"], 3)
        self.assertEqual(lookup.executions, [{"notice_id": "N-042"}, {"notice_id": "N-042"}])

    def test_step_cap(self):
        lookup = FakeLookup()
        model = ScriptedModel([
            tool_call("get_notice", {"notice_id": "N-001"}),
            tool_call("get_notice", {"notice_id": "N-002"}),
            final("done"),
        ])
        result = run_agent("Anything", model, make_fake_tools(lookup), max_steps=2)
        self.assertEqual(result["status"], "step_limit")
        self.assertEqual(len(model.requests), 2)
        self.assertEqual(model.replies, [final("done")])
        self.assertIsNone(result["final_answer"])


class TestLoop(unittest.TestCase):
    def test_record_fields(self):
        model = ScriptedModel([final("Hello")])
        result = run_agent("Hi", model, make_fake_tools(FakeLookup()), task_id="T00", run_id="r1")
        self.assertEqual(result["task_id"], "T00")
        self.assertEqual(result["run_id"], "r1")
        self.assertEqual(result["tokens"], {"input": 10, "output": 5})
        self.assertAlmostEqual(result["cost_usd"], (10 * 0.15 + 5 * 0.60) / 1000000)
        self.assertGreaterEqual(result["wall_clock_ms"], 0)
        self.assertEqual(result["trace"][0]["final_answer"], "Hello")

    def test_run_id_is_made_when_missing(self):
        first = run_agent("Hi", ScriptedModel([final("a")]), make_fake_tools(FakeLookup()))
        second = run_agent("Hi", ScriptedModel([final("a")]), make_fake_tools(FakeLookup()))
        self.assertNotEqual(first["run_id"], second["run_id"])

    def test_missing_token_counts_give_null(self):
        model = ScriptedModel([tool_call("get_notice", {"notice_id": "N-001"}), final("a")],
                              input_tokens=None, output_tokens=None)
        result = run_agent("Hi", model, make_fake_tools(FakeLookup()))
        self.assertEqual(result["tokens"], {"input": None, "output": None})
        self.assertIsNone(result["cost_usd"])

    def test_other_tool_errors_become_observations(self):
        def broken(notice_id):
            raise KeyError(notice_id)
        model = ScriptedModel([tool_call("get_notice", {"notice_id": "N-001"}), final("sorry")])
        result = run_agent("Hi", model, make_fake_tools(broken))
        self.assertEqual(result["trace"][0]["observation"]["error"], "tool_error")
        self.assertIn("KeyError", model.requests[1][-1]["content"])
        self.assertEqual(result["status"], "completed")

    def test_system_prompt_lists_tools(self):
        model = ScriptedModel([final("a")])
        run_agent("Hi", model, make_fake_tools(FakeLookup()))
        self.assertIn("get_notice", model.requests[0][0]["content"])
        self.assertEqual(model.requests[0][1], {"role": "user", "content": "Hi"})


class TestParseReply(unittest.TestCase):
    def setUp(self):
        self.tools = make_fake_tools(FakeLookup())

    def test_bad_replies(self):
        cases = {
            "not json": "reply is not valid JSON",
            "[1, 2]": "reply is not a JSON object",
            json.dumps({"final": ""}): "final answer must be a non-empty string",
            json.dumps({"final": 5}): "final answer must be a non-empty string",
            tool_call("delete_all", {}): "unknown tool: delete_all",
            json.dumps({"tool": "get_notice", "args": "N-001"}): "args must be a JSON object",
            json.dumps({"answer": "x"}): "reply has neither 'tool' nor 'final'",
        }
        for text, message in cases.items():
            action, error = parse_reply(text, self.tools)
            self.assertIsNone(action)
            self.assertEqual(error, message)

    def test_good_tool_call(self):
        action, error = parse_reply(tool_call("get_notice", {"notice_id": "N-001"}), self.tools)
        self.assertIsNone(error)
        self.assertEqual(action, {"type": "tool", "tool": "get_notice", "args": {"notice_id": "N-001"}})

    def test_check_args(self):
        spec = {"args": {"limit": "integer", "category": "string"}, "required": ["limit"]}
        self.assertIsNone(check_args({"limit": 5}, spec))
        self.assertIsNone(check_args({"limit": 5, "category": "fee"}, spec))
        self.assertEqual(check_args({}, spec), "missing required argument: limit")
        self.assertEqual(check_args({"limit": "5"}, spec), "argument limit must be integer")
        self.assertEqual(check_args({"limit": True}, spec), "argument limit must be integer")
        self.assertEqual(check_args({"limit": 5, "color": "red"}, spec), "unknown argument: color")


if __name__ == "__main__":
    unittest.main()
