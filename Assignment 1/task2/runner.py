import csv
import json
import os

import lm
from tokens import OPTIONS, SYSTEM_PROMPT, measure

RESULT_COLUMNS = ["id", "category", "language", "prompt", "output", "input_tokens", "output_tokens",
                  "cost_usd", "latency_s", "truncated"]


def load_dataset(path="dataset.tsv"):
    with open(path, encoding="utf-8") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def measure_baseline(send, model):
    return measure(".", send, model)["input_tokens"]


def run_all(pairs, send=lm.send_chat, model=lm.MODEL, out_folder="outputs"):
    os.makedirs(out_folder, exist_ok=True)

    baseline = measure_baseline(send, model)
    with open(os.path.join(out_folder, "baseline.json"), "w", encoding="utf-8") as file:
        json.dump({"model": model, "system_prompt": SYSTEM_PROMPT, "options": OPTIONS,
                   "tiny_prompt": ".", "baseline_input_tokens": baseline}, file, indent=2)

    rows = []
    for pair in pairs:
        for language in ["english", "bangla"]:
            prompt = pair[language]
            result = measure(prompt, send, model)
            row = {
                "id": pair["id"],
                "category": pair["category"],
                "language": language,
                "prompt": prompt,
                "output": result["output"],
                "input_tokens": result["input_tokens"],
                "output_tokens": result["output_tokens"],
                "cost_usd": round(result["cost_usd"], 8),
                "latency_s": result["latency_s"],
                "truncated": result["truncated"],
            }
            rows.append(row)
            print(pair["id"] + " " + language + ": " + str(row["input_tokens"]) + " in, "
                  + str(row["output_tokens"]) + " out")

    with open(os.path.join(out_folder, "results.csv"), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    run_all(load_dataset())


if __name__ == "__main__":
    main()
