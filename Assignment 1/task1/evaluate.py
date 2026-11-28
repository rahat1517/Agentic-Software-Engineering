import argparse
import csv
import json
import os
import sqlite3

from agent import run_agent
from build_db import build_database
from checker import check_answer, failure_type
from questions import QUESTIONS
from safe_sql import DB_PATH

TRIALS = 3


def compute_expected(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    expected = {}
    for question in QUESTIONS:
        if question["sql"] == "":
            expected[question["id"]] = "cannot answer"
        else:
            expected[question["id"]] = conn.execute(question["sql"]).fetchone()[0]
    conn.close()
    return expected


def save_questions(expected, folder):
    with open(os.path.join(folder, "questions_expected.csv"), "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "kind", "type", "question", "expected_answer", "reference_sql"])
        for question in QUESTIONS:
            writer.writerow([question["id"], question["kind"], question["type"], question["question"],
                             expected[question["id"]], question["sql"]])


def make_summary(records, variant, trials):
    total = len(records)
    passed = sum(1 for record in records if record["passed"])

    by_question = {}
    for record in records:
        by_question.setdefault(record["id"], []).append(record["passed"])
    all_passed = sum(1 for results in by_question.values() if all(results))

    failures = {}
    for record in records:
        if not record["passed"]:
            failures.setdefault(record["failure"], []).append(record)

    statuses = {}
    for record in records:
        statuses[record["status"]] = statuses.get(record["status"], 0) + 1

    return {
        "variant": variant,
        "questions": len(by_question),
        "trials": trials,
        "runs": total,
        "pass_at_1": round(passed / total, 3),
        "pass_pow_3": round(all_passed / len(by_question), 3),
        "mean_tokens": round(sum(r["total_tokens"] for r in records) / total, 1),
        "mean_time_s": round(sum(r["time_s"] for r in records) / total, 2),
        "statuses": statuses,
        "failures": {
            name: {
                "count": len(items),
                "example_question": items[0]["question"],
                "example_answer": items[0]["answer"],
                "example_sql": items[0]["sql_written"],
            }
            for name, items in sorted(failures.items(), key=lambda pair: -len(pair[1]))
        },
    }


def write_summary_md(summary, folder):
    lines = [
        "# Task 1 results: variant " + summary["variant"],
        "",
        "- Questions: " + str(summary["questions"]) + ", trials: " + str(summary["trials"])
        + ", runs: " + str(summary["runs"]),
        "- pass@1 = " + str(summary["pass_at_1"]),
        "- pass^3 = " + str(summary["pass_pow_3"]),
        "- Mean tokens per run: " + str(summary["mean_tokens"]),
        "- Mean time per run: " + str(summary["mean_time_s"]) + " s",
        "- Statuses: " + json.dumps(summary["statuses"]),
        "",
        "## Failures",
        "",
    ]
    for name, info in summary["failures"].items():
        lines.append("### " + name + " (" + str(info["count"]) + ")")
        lines.append("")
        lines.append("- Question: " + info["example_question"])
        lines.append("- Answer: " + info["example_answer"])
        lines.append("- SQL: " + json.dumps(info["example_sql"]))
        lines.append("")
    with open(os.path.join(folder, "summary.md"), "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", default="v1", choices=["v1", "v2"])
    args = parser.parse_args()

    if not os.path.exists(DB_PATH):
        build_database()

    folder = os.path.join("outputs", args.variant)
    os.makedirs(folder, exist_ok=True)
    expected = compute_expected()
    save_questions(expected, folder)

    records = []
    with open(os.path.join(folder, "run_log.jsonl"), "w", encoding="utf-8") as log:
        for question in QUESTIONS:
            for trial in range(1, TRIALS + 1):
                result = run_agent(question["question"], variant=args.variant)
                passed = check_answer(result, question, expected[question["id"]])
                record = {"id": question["id"], "kind": question["kind"], "trial": trial,
                          "expected": expected[question["id"]], "passed": passed}
                record.update(result)
                record["failure"] = "" if passed else failure_type(result, question)
                records.append(record)
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
                log.flush()
                print("Q" + str(question["id"]) + " trial " + str(trial) + ": "
                      + ("PASS" if passed else "FAIL") + " (" + result["status"] + ")")

    summary = make_summary(records, args.variant, TRIALS)
    with open(os.path.join(folder, "summary.json"), "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, ensure_ascii=False)
    write_summary_md(summary, folder)
    print("pass@1 = " + str(summary["pass_at_1"]) + ", pass^3 = " + str(summary["pass_pow_3"]))


if __name__ == "__main__":
    main()
