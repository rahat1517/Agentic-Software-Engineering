import hashlib
import json
import math
import os
import statistics
import uuid

import lm
from graders import grade
from loop import MAX_STEPS, SYSTEM_PROMPT, run_agent
from tasks import FIXTURE, TASKS
from tools import load_notices, make_tools

TRIALS = 3


def corpus_version(path=FIXTURE):
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()[:12]


def p95(values):
    ordered = sorted(values)
    index = math.ceil(0.95 * len(ordered)) - 1
    return ordered[index]


def compute_metrics(records):
    by_task = {}
    for record in records:
        by_task.setdefault(record["task_id"], []).append(record["passed"])
    tasks = len(by_task)
    return {
        "pass_at_3": round(sum(1 for results in by_task.values() if any(results)) / tasks, 3),
        "pass_pow_3": round(sum(1 for results in by_task.values() if all(results)) / tasks, 3),
        "per_trial_pass_rate": round(sum(1 for record in records if record["passed"]) / len(records), 3),
    }


def failure_reasons(records):
    reasons = {}
    for record in records:
        if not record["passed"]:
            reasons[record["reason"]] = reasons.get(record["reason"], 0) + 1
    return dict(sorted(reasons.items(), key=lambda pair: -pair[1]))


def total_cost(records):
    costs = [record["cost_usd"] for record in records]
    if None in costs:
        return None
    return sum(costs)


def make_summary(records, model_name):
    times = [record["wall_clock_ms"] for record in records]
    summary = {
        "model": model_name,
        "settings": {"options": lm.OPTIONS, "max_steps": MAX_STEPS, "trials": TRIALS},
        "corpus": FIXTURE,
        "corpus_version": corpus_version(),
        "system_prompt": SYSTEM_PROMPT,
        "runs": len(records),
        "metrics": compute_metrics(records),
        "failure_reasons": failure_reasons(records),
        "median_ms": statistics.median(times),
        "p95_ms": p95(times),
        "total_cost_usd": total_cost(records),
    }
    return summary


def write_summary_md(summary, path):
    metrics = summary["metrics"]
    lines = [
        "# Evaluation summary",
        "",
        "- Model: " + summary["model"] + ", settings: " + json.dumps(summary["settings"]),
        "- Corpus: " + summary["corpus"] + " (sha256 " + summary["corpus_version"] + ")",
        "- Runs: " + str(summary["runs"]),
        "",
        "| metric | value |",
        "|---|---|",
        "| pass@3 | " + str(metrics["pass_at_3"]) + " |",
        "| pass^3 | " + str(metrics["pass_pow_3"]) + " |",
        "| per-trial pass rate | " + str(metrics["per_trial_pass_rate"]) + " |",
        "| median time (ms) | " + str(summary["median_ms"]) + " |",
        "| p95 time (ms) | " + str(summary["p95_ms"]) + " |",
        "| total cost (USD) | " + str(summary["total_cost_usd"]) + " |",
        "",
        "## Failure reasons",
        "",
    ]
    if not summary["failure_reasons"]:
        lines.append("No failures.")
    for reason, count in summary["failure_reasons"].items():
        lines.append("- " + reason + ": " + str(count))
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")


def main(model=lm.ollama_model, model_name=lm.MODEL, folder="outputs"):
    os.makedirs(folder, exist_ok=True)
    records = []
    with open(os.path.join(folder, "runs.jsonl"), "w", encoding="utf-8") as file:
        for task in TASKS:
            for trial in range(1, TRIALS + 1):
                tools = make_tools(load_notices(FIXTURE))
                run_id = task["id"] + "-trial" + str(trial) + "-" + uuid.uuid4().hex[:8]
                record = run_agent(task["prompt"], model, tools, task_id=task["id"], run_id=run_id)
                passed, reason = grade(task, record["status"], record["final_answer"])
                record["trial"] = trial
                record["passed"] = passed
                record["reason"] = reason
                records.append(record)
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(run_id, "PASS" if passed else "FAIL", "-", reason)

    summary = make_summary(records, model_name)
    with open(os.path.join(folder, "summary.json"), "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)
    write_summary_md(summary, os.path.join(folder, "summary.md"))
    print("pass@3:", summary["metrics"]["pass_at_3"], "pass^3:", summary["metrics"]["pass_pow_3"],
          "per-trial:", summary["metrics"]["per_trial_pass_rate"])
    return summary


if __name__ == "__main__":
    main()
