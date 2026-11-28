import os
import re
import sqlite3
import urllib.parse

DB_PATH = "shop.db"
ROW_LIMIT = 50
BLOCKED_WORDS = ["insert", "update", "delete", "drop", "create", "alter", "replace", "attach", "detach",
                 "pragma", "vacuum", "reindex", "truncate"]


def check_sql(sql):
    text = sql.strip()
    if text.endswith(";"):
        text = text[:-1].strip()
    if text == "":
        return "Error: the query is empty."
    if ";" in text:
        return "Error: only one statement is allowed."
    lower = text.lower()
    if not (lower.startswith("select") or lower.startswith("with")):
        return "Error: only SELECT queries are allowed."
    words = re.findall(r"[a-z_]+", lower)
    for word in BLOCKED_WORDS:
        if word in words:
            return "Error: " + word.upper() + " is not allowed. Only SELECT queries are allowed."
    return None


def run_select(sql, db_path=DB_PATH, row_limit=ROW_LIMIT):
    problem = check_sql(sql)
    if problem:
        return {"ok": False, "error": problem}

    text = sql.strip()
    if text.endswith(";"):
        text = text[:-1]

    uri = "file:" + urllib.parse.quote(os.path.abspath(db_path)) + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as error:
        return {"ok": False, "error": "Could not open database: " + str(error)}

    try:
        cur = conn.execute(text)
        columns = [column[0] for column in cur.description]
        rows = cur.fetchmany(row_limit + 1)
    except sqlite3.Error as error:
        return {"ok": False, "error": "SQL error: " + str(error)}
    finally:
        conn.close()

    truncated = len(rows) > row_limit
    rows = [list(row) for row in rows[:row_limit]]
    return {"ok": True, "columns": columns, "rows": rows, "truncated": truncated}
