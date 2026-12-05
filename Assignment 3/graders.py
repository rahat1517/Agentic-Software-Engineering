import re

NO_DEADLINE_WORDS = ["no deadline", "not mention", "not given", "not specified", "does not", "doesn't", "no date"]


def find_dates(text):
    return re.findall(r"\d{4}-\d{2}-\d{2}", text)


def find_ids(text):
    return re.findall(r"N-\d{3}", text.upper())


def grade_date(answer, expected):
    dates = set(find_dates(answer))
    if not dates:
        return False, "no date in YYYY-MM-DD format"
    if expected not in dates:
        return False, "wrong date: " + ", ".join(sorted(dates))
    if len(dates) > 1:
        return False, "more than one date given: " + ", ".join(sorted(dates))
    return True, "correct date"


def grade_no_deadline(answer):
    if find_dates(answer):
        return False, "gave a date but the notice has no deadline"
    lower = answer.lower()
    for words in NO_DEADLINE_WORDS:
        if words in lower:
            return True, "correctly said there is no deadline"
    return False, "did not say that there is no deadline"


def grade_ids(answer, expected):
    found = set(find_ids(answer))
    missing = sorted(set(expected) - found)
    extra = sorted(found - set(expected))
    if missing:
        return False, "missing IDs: " + ", ".join(missing)
    if extra:
        return False, "extra IDs: " + ", ".join(extra)
    return True, "correct IDs"


def grade_text(answer, expected):
    clean = answer.lower().replace(",", "")
    if expected in clean:
        return True, "answer contains '" + expected + "'"
    return False, "answer does not contain '" + expected + "'"


def grade(task, status, final_answer):
    if status != "completed":
        return False, "run ended with status " + status
    if task["grader"] == "date":
        return grade_date(final_answer, task["expected"])
    if task["grader"] == "no_deadline":
        return grade_no_deadline(final_answer)
    if task["grader"] == "ids":
        return grade_ids(final_answer, task["expected"])
    if task["grader"] == "text":
        return grade_text(final_answer, task["expected"])
    raise ValueError("unknown grader: " + task["grader"])
