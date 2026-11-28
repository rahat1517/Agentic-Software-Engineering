import re

REFUSAL_WORDS = ["cannot", "can't", "can not", "unable", "not available", "no data", "no information",
                 "does not", "doesn't", "not possible", "not in the database", "no column", "not stored"]


def find_numbers(text):
    clean = text.replace(",", "")
    return [float(number) for number in re.findall(r"-?\d+(?:\.\d+)?", clean)]


def number_matches(answer, expected):
    tolerance = max(abs(expected) * 0.01, 0.05)
    for number in find_numbers(answer):
        if abs(number - expected) <= tolerance:
            return True
    return False


def is_refusal(answer):
    lower = answer.lower()
    for word in REFUSAL_WORDS:
        if word in lower:
            return True
    return False


def check_answer(result, question, expected):
    if result["status"] != "ok":
        return False
    answer = result["answer"]
    if question["type"] == "number":
        return number_matches(answer, float(expected))
    if question["type"] == "text":
        return str(expected).lower() in answer.lower()
    return is_refusal(answer) and find_numbers(answer) == []


def failure_type(result, question):
    if result["status"] != "ok":
        return "stopped: " + result["status"]
    if question["type"] == "none":
        return "made up an answer for an unanswerable question"
    if len(result["tool_calls"]) == 0:
        return "answered without calling a tool"
    for call in result["tool_calls"]:
        if call["result"].get("ok") is False:
            return "SQL or tool error, then wrong answer"
    return "wrong SQL logic (query ran but answer is wrong)"
