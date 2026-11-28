import json
import os

import lm
from validate import check_output, load_schema

RUNS = 3
METHODS = ["prompt_only", "grammar"]

PROMPT = """Read the university notice below and extract these fields as one JSON object:
- title (string, required): a short title for the notice
- category (string, required): one of "exam", "holiday", "event", "fee", "class"
- date (string, required): the main date in the format YYYY-MM-DD
- department (string or null): the department named in the notice
- location (string or null): the place named in the notice
Reply with the JSON object only.

Notice:
"""


def load_jsonl(path):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip() != ""]


def options_for_run(run):
    return {"temperature": 0.7, "seed": run, "num_predict": 200}


def grammar_format(schema):
    return {key: value for key, value in schema.items() if key != "schema_version"}


def extract_one(notice, method, run, schema, send=lm.send_chat, ledger_path=lm.LEDGER_PATH):
    messages = [{"role": "user", "content": PROMPT + notice["text"]}]
    fmt = grammar_format(schema) if method == "grammar" else None
    label = method + "/run" + str(run) + "/notice" + str(notice["id"])
    reply = lm.chat(messages, label, options_for_run(run), fmt=fmt, send=send, ledger_path=ledger_path)
    data, errors = check_output(reply["text"], schema)
    return {
        "id": notice["id"],
        "method": method,
        "run": run,
        "raw_output": reply["text"],
        "parsed": data,
        "valid": data is not None and errors == [],
        "errors": errors,
        "input_tokens": reply["input_tokens"],
        "output_tokens": reply["output_tokens"],
        "cost_usd": reply["cost_usd"],
    }


def run_all(notices, schema, send=lm.send_chat, folder="outputs"):
    os.makedirs(folder, exist_ok=True)
    ledger_path = os.path.join(folder, "ledger.csv")
    if os.path.exists(ledger_path):
        os.remove(ledger_path)
    results = []
    for method in METHODS:
        for run in range(1, RUNS + 1):
            path = os.path.join(folder, method + "_run" + str(run) + ".jsonl")
            with open(path, "w", encoding="utf-8") as file:
                for notice in notices:
                    result = extract_one(notice, method, run, schema, send, ledger_path)
                    results.append(result)
                    file.write(json.dumps(result, ensure_ascii=False) + "\n")
                    print(method, "run", run, "notice", notice["id"], "valid" if result["valid"] else "INVALID")
    return results


if __name__ == "__main__":
    run_all(load_jsonl("notices.jsonl"), load_schema())
