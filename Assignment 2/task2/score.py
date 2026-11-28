import json
import os
import statistics

from extract import METHODS, RUNS, load_jsonl

FIELDS = ["title", "category", "date", "department", "location"]


def clean(value):
    if value is None:
        return ""
    return str(value).strip().lower()


def count_correct_fields(parsed, key):
    if parsed is None or not isinstance(parsed, dict):
        return 0
    correct = 0
    for field in FIELDS:
        if clean(parsed.get(field)) == clean(key.get(field)):
            correct += 1
    return correct


def score_run(results, answer_key):
    keys = {row["id"]: row for row in answer_key}
    invalid = sum(1 for result in results if not result["valid"])
    correct = sum(count_correct_fields(result["parsed"], keys[result["id"]]) for result in results)
    return {
        "invalid_rate": invalid / len(results),
        "field_accuracy": correct / (len(results) * len(FIELDS)),
        "cost_usd": sum(result["cost_usd"] for result in results),
    }


def spread(values):
    return {
        "mean": round(statistics.mean(values), 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "stdev": round(statistics.pstdev(values), 4),
    }


def summarize(folder="outputs", answer_key_path="answer_key.jsonl"):
    answer_key = load_jsonl(answer_key_path)
    summary = {}
    for method in METHODS:
        runs = []
        for run in range(1, RUNS + 1):
            results = load_jsonl(os.path.join(folder, method + "_run" + str(run) + ".jsonl"))
            runs.append(score_run(results, answer_key))
        summary[method] = {
            "runs": runs,
            "invalid_rate": spread([run["invalid_rate"] for run in runs]),
            "field_accuracy": spread([run["field_accuracy"] for run in runs]),
            "cost_per_run_usd": spread([run["cost_usd"] for run in runs]),
            "total_cost_usd": sum(run["cost_usd"] for run in runs),
        }
    return summary


def write_report(summary, folder="outputs"):
    lines = ["# Task 2 results", "",
             "| method | measure | mean | min | max | stdev |",
             "|---|---|---|---|---|---|"]
    for method, info in summary.items():
        for measure in ["invalid_rate", "field_accuracy", "cost_per_run_usd"]:
            values = info[measure]
            lines.append("| " + method + " | " + measure + " | " + str(values["mean"]) + " | "
                         + str(values["min"]) + " | " + str(values["max"]) + " | " + str(values["stdev"]) + " |")
    lines.append("")
    for method, info in summary.items():
        lines.append("Total cost " + method + ": $" + str(round(info["total_cost_usd"], 6)))
        lines.append("")
    with open(os.path.join(folder, "summary.md"), "w", encoding="utf-8") as file:
        file.write("\n".join(lines))
    with open(os.path.join(folder, "summary.json"), "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)


if __name__ == "__main__":
    result = summarize()
    write_report(result)
    for name, data in result.items():
        print(name, "invalid rate:", data["invalid_rate"]["mean"], "field accuracy:", data["field_accuracy"]["mean"],
              "total cost: $" + str(round(data["total_cost_usd"], 6)))
