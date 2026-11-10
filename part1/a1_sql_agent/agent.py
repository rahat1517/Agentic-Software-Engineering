from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Optional

from .prompts import system_prompt

MAX_RESULT_CHARS = 1500      
PREVIEW_CHARS = 600           

@dataclass
class RunRecord:
    question: str
    status: str = "error"
    final_answer: Optional[str] = None
    steps: int = 0
    tool_calls: list = field(default_factory=list) 
    sql_written: list = field(default_factory=list)
    invalid_replies: int = 0
    no_tool_final: bool = False                      
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    elapsed_s: float = 0.0
    error: Optional[str] = None


def parse_action(text: str) -> dict:
    text = (text or "").strip()
    obj = None
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        if start >= 0:
            try:
                obj, _ = json.JSONDecoder().raw_decode(text[start:])
            except json.JSONDecodeError:
                obj = None
    if not isinstance(obj, dict):
        raise ValueError("reply is not a JSON object")
    if "final" in obj:
        return {"final": str(obj["final"])}
    name = obj.get("tool") or obj.get("name")
    if not isinstance(name, str):
        raise ValueError('JSON must contain "tool" or "final"')
    args = obj.get("args", obj.get("arguments", obj.get("parameters", {})))
    return {"tool": name, "args": args if isinstance(args, dict) else {}}


def run_agent(question, backend, toolbox, model, variant="v2", max_steps=6, token_budget=20000,options=None) -> RunRecord:
    rec = RunRecord(question=question)
    messages = [{"role": "system", "content": system_prompt(variant, toolbox.schema, toolbox.describe())},
                {"role": "user", "content": question}]
    t0 = time.perf_counter()
    bounced = False
    for step in range(1, max_steps + 1):
        if rec.total_tokens + toolbox.extra_tokens >= token_budget:
            rec.status = "budget"
            break
        rec.steps = step
        try:
            reply = backend.chat(model, messages, options=options, fmt="json")
        except Exception as exc: 
            rec.status, rec.error = "error", f"{type(exc).__name__}: {exc}"
            break
        rec.prompt_tokens += reply.prompt_tokens or 0
        rec.completion_tokens += reply.completion_tokens or 0
        rec.total_tokens = rec.prompt_tokens + rec.completion_tokens
        messages.append({"role": "assistant", "content": reply.content})

        try:
            action = parse_action(reply.content)
        except ValueError as exc:
            rec.invalid_replies += 1
            messages.append({"role": "user", "content":
                             f'Invalid reply ({exc}). Reply with exactly one JSON object: '
                             '{"tool": "...", "args": {...}} or {"final": "..."}.'})
            continue

        if "final" in action:
            used_tool = any(tc["ok"] for tc in rec.tool_calls)
            if not used_tool and not bounced:
                bounced = True
                messages.append({"role": "user", "content":
                                 "You must call a tool before giving a final answer. Call a tool now."})
                continue
            rec.final_answer, rec.status = action["final"], "ok"
            rec.no_tool_final = not used_tool
            break

        result = toolbox.call(action["tool"], action["args"])
        text = json.dumps(result, default=str)
        rec.tool_calls.append({"step": step, "tool": action["tool"], "args": action["args"],
                               "ok": bool(result.get("ok")), "result": text[:PREVIEW_CHARS]})
        if action["tool"] == "run_sql" and "query" in action["args"]:
            rec.sql_written.append(str(action["args"]["query"]))
        if action["tool"] == "generate_sql" and result.get("ok"):
            rec.sql_written.append(result["sql"])
        messages.append({"role": "user", "content":
                         f"TOOL RESULT ({action['tool']}): {text[:MAX_RESULT_CHARS]}"})
    else:
        rec.status = "step_cap"

    rec.total_tokens += toolbox.extra_tokens
    rec.elapsed_s = round(time.perf_counter() - t0, 3)
    return rec
