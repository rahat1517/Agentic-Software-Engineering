from __future__ import annotations

import ast
import json
import operator
import re
import sqlite3
from pathlib import Path

from .safe_sql import connect_readonly, execute_sql


def schema_text(db_path) -> str:
    con = connect_readonly(db_path)
    try:
        rows = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    finally:
        con.close()
    return "\n".join(r[0].strip() + ";" for r in rows)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}


def safe_eval(expression: str):
    """Evaluate plain arithmetic (+ - * / // % **, parentheses, round, abs). Nothing else."""
    if not isinstance(expression, str) or len(expression) > 200:
        raise ValueError("expression must be a string of at most 200 characters")
    tree = ast.parse(expression.strip(), mode="eval")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            a, b = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(b) > 100:
                raise ValueError("exponent too large")
            return _OPS[type(node.op)](a, b)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ("round", "abs") and not node.keywords):
            fn = round if node.func.id == "round" else abs
            return fn(*[ev(a) for a in node.args])
        raise ValueError("unsupported expression (only numbers and + - * / // % ** round abs are allowed)")

    return ev(tree)


def extract_sql(text: str) -> str:
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip()


class Toolbox:
    def __init__(self, db_path, sql_mode: str = "inline", backend=None, model=None,
                 max_rows: int = 50, hints: str = "", gen_options=None):
        if sql_mode not in ("inline", "tool"):
            raise ValueError("sql_mode must be 'inline' or 'tool'")
        if sql_mode == "tool" and (backend is None or model is None):
            raise ValueError("tool mode needs a backend and a model")
        self.db_path, self.sql_mode = db_path, sql_mode
        self.backend, self.model = backend, model
        self.max_rows, self.hints, self.gen_options = max_rows, hints, gen_options or {}
        self.schema = schema_text(db_path)
        self.extra_tokens = 0     # tokens spent inside generate_sql, counted against the agent budget

    def describe(self) -> str:
        lines = ['- get_schema: args {} -> the CREATE TABLE statements of the database.']
        if self.sql_mode == "tool":
            lines.append('- generate_sql: args {"question": "<plain-English data question>"} -> a SQLite SELECT query '
                         "written for you (it is NOT executed).")
        lines.append('- run_sql: args {"query": "<one SQLite SELECT statement>"} -> columns and rows '
                     f"(at most {self.max_rows}), or an error message.")
        lines.append('- calculator: args {"expression": "<arithmetic, e.g. (120-100)*100/100>"} -> the number.')
        return "\n".join(lines)

    def call(self, name, args) -> dict:
        args = args if isinstance(args, dict) else {}
        try:
            if name == "get_schema":
                return {"ok": True, "schema": self.schema}
            if name == "run_sql":
                if "query" not in args:
                    return {"ok": False, "error": "missing argument 'query'"}
                return execute_sql(self.db_path, args["query"], self.max_rows)
            if name == "calculator":
                if "expression" not in args:
                    return {"ok": False, "error": "missing argument 'expression'"}
                value = safe_eval(args["expression"])
                return {"ok": True, "result": round(value, 6) if isinstance(value, float) else value}
            if name == "generate_sql" and self.sql_mode == "tool":
                if "question" not in args:
                    return {"ok": False, "error": "missing argument 'question'"}
                return self._generate_sql(str(args["question"]))
            return {"ok": False, "error": f"unknown tool '{name}'"}
        except Exception as exc:  # a tool must never crash the loop
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    def _generate_sql(self, question: str) -> dict:
        system = ("You write ONE SQLite SELECT query that answers the question.\nSchema:\n" + self.schema
                  + ("\n" + self.hints if self.hints else "") + "\nReturn ONLY the SQL, no explanation.")
        reply = self.backend.chat(self.model, [{"role": "system", "content": system},
                                               {"role": "user", "content": question}], options=self.gen_options)
        self.extra_tokens += (reply.prompt_tokens or 0) + (reply.completion_tokens or 0)
        return {"ok": True, "sql": extract_sql(reply.content)}
