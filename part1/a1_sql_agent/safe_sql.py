from __future__ import annotations

import re
import sqlite3
from pathlib import Path

MAX_ROWS = 50
MAX_PROGRESS_TICKS = 300 

FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "create", "replace", "attach", "detach",
    "pragma", "vacuum", "reindex", "truncate", "begin", "commit", "rollback", "savepoint", "release",
}


class SqlRejected(ValueError):
    """Raised when a SQL query is rejected by validate()."""

def _blank_literals(sql: str) -> str:
    out, i, n, quote = [], 0, len(sql), None
    while i < n:
        c = sql[i]
        if quote:
            if c == quote:
                if i + 1 < n and sql[i + 1] == quote:   
                    out.append("  ")
                    i += 2
                    continue
                quote = None
            out.append(" ")
        elif c in "'\"`":
            quote = c
            out.append(" ")
        else:
            out.append(c)
        i += 1
    if quote:
        raise SqlRejected("unterminated quote")
    return "".join(out)


def validate(sql) -> str:
    if not isinstance(sql, str) or not sql.strip():
        raise SqlRejected("empty query")
    s = sql.strip()
    if s.endswith(";"):
        s = s[:-1].rstrip()
    bare = _blank_literals(s)
    if "--" in bare or "/*" in bare:
        raise SqlRejected("comments are not allowed")
    if ";" in bare:
        raise SqlRejected("only one statement is allowed")
    words = re.findall(r"[a-z_]+", bare.lower())
    if not words or words[0] not in ("select", "with") or "select" not in words:
        raise SqlRejected("only SELECT queries are allowed")
    bad = sorted(FORBIDDEN.intersection(words))
    if bad:
        raise SqlRejected(f"forbidden keyword: {bad[0].upper()}")
    return s


_ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
if hasattr(sqlite3, "SQLITE_RECURSIVE"):
    _ALLOWED_ACTIONS.add(sqlite3.SQLITE_RECURSIVE)


def _authorizer(action, *_args):
    return sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def connect_readonly(db_path) -> sqlite3.Connection:
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def execute_sql(db_path, sql, max_rows: int = MAX_ROWS) -> dict:
    """Run one read-only query. Never raises: returns {"ok": True, ...} or {"ok": False, "error": ...}."""
    try:
        query = validate(sql)
    except SqlRejected as exc:
        return {"ok": False, "error": f"Rejected: {exc}. Send exactly one SELECT statement."}
    try:
        con = connect_readonly(db_path)
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"Cannot open database read-only: {exc}"}
    try:
        con.execute("PRAGMA query_only = ON")
        con.set_authorizer(_authorizer)
        ticks = {"n": 0}

        def progress():
            ticks["n"] += 1
            return 1 if ticks["n"] > MAX_PROGRESS_TICKS else 0

        con.set_progress_handler(progress, 10_000)
        cur = con.execute(query)
        columns = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(max_rows + 1)
        return {"ok": True, "columns": columns, "rows": [list(r) for r in rows[:max_rows]],
                "truncated": len(rows) > max_rows}
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"SQL error: {exc}"}
    finally:
        con.close()
