import json
import time

import lm
from prompts import build_system_prompt
from safe_sql import DB_PATH
from tools import get_schema, run_tool

MAX_STEPS = 6
TOKEN_BUDGET = 20000


def ollama_model(messages):
    return lm.chat(messages, json_mode=True, options={"temperature": 0.7, "num_ctx": 8192})


def parse_reply(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            return None
        try:
            data = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
    if not isinstance(data, dict):
        return None
    return data


def run_agent(question, model=ollama_model, db_path=DB_PATH, variant="v1",
              max_steps=MAX_STEPS, token_budget=TOKEN_BUDGET):
    schema = get_schema(db_path)
    messages = [
        {"role": "system", "content": build_system_prompt(schema, variant)},
        {"role": "user", "content": question},
    ]
    tool_calls = []
    input_tokens = 0
    output_tokens = 0
    status = "step_cap"
    answer = ""
    steps = 0
    start = time.time()

    for step in range(max_steps):
        steps = step + 1
        try:
            reply = model(messages)
        except Exception as error:
            status = "error"
            answer = "Model call failed: " + str(error)
            break

        input_tokens += reply["input_tokens"]
        output_tokens += reply["output_tokens"]
        messages.append({"role": "assistant", "content": reply["text"]})
        data = parse_reply(reply["text"])

        if data is not None and "final" in data:
            status = "ok"
            answer = str(data["final"])
            break

        if data is None:
            result = {"ok": False, "error": "Error: your reply was not valid JSON. Reply with one JSON object."}
        elif "tool" in data:
            args = data.get("args")
            if not isinstance(args, dict):
                args = {}
            result = run_tool(data["tool"], args, db_path)
            tool_calls.append({"tool": data["tool"], "args": args, "result": result})
        else:
            result = {"ok": False, "error": "Error: use the key \"tool\" or the key \"final\"."}

        messages.append({"role": "user", "content": "TOOL RESULT: " + json.dumps(result)})

        if input_tokens + output_tokens >= token_budget:
            status = "budget"
            break

    sql_written = [call["args"].get("sql", "") for call in tool_calls if call["tool"] == "run_sql"]
    return {
        "question": question,
        "variant": variant,
        "status": status,
        "answer": answer,
        "steps": steps,
        "tool_calls": tool_calls,
        "sql_written": sql_written,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "time_s": round(time.time() - start, 2),
    }
