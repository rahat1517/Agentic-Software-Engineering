import csv
import json
import os
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:3b"
INPUT_PRICE_PER_MILLION = 0.15
OUTPUT_PRICE_PER_MILLION = 0.60
LEDGER_PATH = os.path.join("outputs", "ledger.csv")
LEDGER_COLUMNS = ["label", "model", "input_tokens", "output_tokens", "cost_usd"]


def send_chat(body):
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read().decode("utf-8"))


def cost_usd(input_tokens, output_tokens):
    return (input_tokens * INPUT_PRICE_PER_MILLION + output_tokens * OUTPUT_PRICE_PER_MILLION) / 1000000


def write_ledger(row, path=LEDGER_PATH):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=LEDGER_COLUMNS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def chat(messages, label, options, fmt=None, model=MODEL, send=send_chat, ledger_path=LEDGER_PATH):
    body = {"model": model, "messages": messages, "stream": False, "options": options}
    if fmt is not None:
        body["format"] = fmt
    response = send(body)
    input_tokens = response.get("prompt_eval_count", 0)
    output_tokens = response.get("eval_count", 0)
    cost = cost_usd(input_tokens, output_tokens)
    write_ledger({"label": label, "model": model, "input_tokens": input_tokens,
                  "output_tokens": output_tokens, "cost_usd": cost}, ledger_path)
    return {"text": response["message"]["content"], "input_tokens": input_tokens,
            "output_tokens": output_tokens, "cost_usd": cost}
