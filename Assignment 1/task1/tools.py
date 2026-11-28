import os
import sqlite3
import urllib.parse

from safe_sql import DB_PATH, run_select


def get_schema(db_path=DB_PATH):
    uri = "file:" + urllib.parse.quote(os.path.abspath(db_path)) + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    rows = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
    conn.close()
    return "\n".join(row[0] + ";" for row in rows)


def run_tool(name, args, db_path=DB_PATH):
    if name == "get_schema":
        return {"ok": True, "schema": get_schema(db_path)}
    if name == "run_sql":
        return run_select(str(args.get("sql", "")), db_path)
    return {"ok": False, "error": "Error: unknown tool '" + str(name) + "'. Use get_schema or run_sql."}
