"""Independent answer checking and failure classification.

Expected values are computed by our own SQL (questions.py) and never by the agent.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from .safe_sql import connect_readonly

_NUM = re.compile(r"-?\d+(?:,\d{3})*(?:\.\d+)?|-?\.\d+")
_REFUSAL = ["cannot", "can't", "can not", "unable", "not available", "no data", "no such", "no column",
            "does not contain", "doesn't contain", "does not have", "doesn't have", "do not have",
            "don't have", "not contain", "not include", "does not include", "doesn't include",
            "not stored", "not tracked", "not recorded", "not possible", "no information", "not in the database",
            "isn't available", "is not available", "does not track", "doesn't track", "not provided",
            "no field", "not part of"]


def compute_expected(db_path, sql: str) -> list:
    """Run the reference SQL (plain read-only connection, CTEs allowed) and return the first row."""
    con = connect_readonly(db_path)
    try:
        row = con.execute(sql).fetchone()
    finally:
        con.close()
    return list(row) if row else []


def numbers_in(text: str) -> list:
    return [float(m.group().replace(",", "")) for m in _NUM.finditer(text or "")]


def check_answer(text: str, expected: list, rel: float = 0.005, abs_tol: float = 0.01):
    """True if every expected value appears in text (numbers within tolerance, strings case-insensitive)."""
    nums, low = numbers_in(text), (text or "").lower()
    missing = []
    for value in expected:
        if isinstance(value, (int, float)):
            tol = max(abs_tol, rel * abs(value))
            if not any(abs(n - value) <= tol for n in nums):
                missing.append(value)
        elif str(value).lower() not in low:
            missing.append(value)
    return (not missing), missing


def is_refusal(text: str) -> bool:
    low = (text or "").lower().replace("\u2019", "'")
    return any(marker in low for marker in _REFUSAL)


def judge(rec: dict, kind: str, expected) -> tuple:
    """Return (passed, failure_type). failure_type is None when passed."""
    if rec["status"] != "ok":
        return False, ("loop_limit" if rec["status"] in ("step_cap", "budget") else "backend_error")
    answer = rec.get("final_answer") or ""
    if kind == "unanswerable":
        return (True, None) if is_refusal(answer) else (False, "fabricated_answer")
    used_data_tool = any(tc["ok"] and tc["tool"] in ("run_sql", "calculator") for tc in rec["tool_calls"])
    if not used_data_tool:
        return False, "no_tool_used"
    if check_answer(answer, expected)[0]:
        return True, None
    if is_refusal(answer):
        return False, "false_refusal"
    tool_text = " ".join(tc["result"] for tc in rec["tool_calls"] if tc["ok"])
    if check_answer(tool_text, expected)[0]:
        return False, "misreported_result"
    sql_errors = sum(1 for tc in rec["tool_calls"] if tc["tool"] == "run_sql" and not tc["ok"])
    if sql_errors:
        return False, "sql_error"
    if rec.get("invalid_replies", 0):
        return False, "bad_json"
    return False, "wrong_sql_logic"
