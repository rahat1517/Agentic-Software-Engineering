"""Run the question set (3 trials each) and write the run log, summary and before/after comparison.

    python -m a1_sql_agent.evaluate --variants v1,v2          # builds data/shop.db if missing
Outputs: outputs/a1/<variant>/{run_log.jsonl, summary.json, summary.md, questions_expected.csv}
         outputs/a1/compare.md  (when more than one variant is run)
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from agentlab.lm import DEFAULT_MODEL, OllamaBackend

from .agent import run_agent
from .build_db import DEFAULT_DB, build
from .checker import compute_expected, judge
from .prompts import sql_hints
from .questions import QUESTIONS
from .tools import Toolbox


def summarize(records: list, trials: int) -> dict:
    by_q: dict = {}
    for r in records:
        by_q.setdefault(r["id"], []).append(r)
    n = len(records)
    pass_at_1 = sum(r["passed"] for r in records) / n
    pass_hat_k = sum(all(x["passed"] for x in rs) for rs in by_q.values()) / len(by_q)
    kinds: dict = {}
    for qid, rs in by_q.items():
        k = kinds.setdefault(rs[0]["kind"], {"runs": [], "all": []})
        k["runs"] += [x["passed"] for x in rs]
        k["all"].append(all(x["passed"] for x in rs))
    per_kind = {k: {"pass_at_1": round(sum(v["runs"]) / len(v["runs"]), 3),
                    f"pass_hat_{trials}": round(sum(v["all"]) / len(v["all"]), 3), "questions": len(v["all"])}
                for k, v in kinds.items()}
    failures = Counter(r["failure_type"] for r in records if not r["passed"])
    examples: dict = {}
    for r in records:
        if not r["passed"] and r["failure_type"] not in examples:
            examples[r["failure_type"]] = {"id": r["id"], "question": r["question"],
                                           "sql": r["sql_written"][-1:] , "answer": (r["final_answer"] or "")[:200],
                                           "status": r["status"]}
    multi = [r for r in records if r["kind"] == "multi"]
    return {
        "runs": n, "questions": len(by_q), "trials": trials,
        "pass_at_1": round(pass_at_1, 3), f"pass_hat_{trials}": round(pass_hat_k, 3),
        "per_kind": per_kind, "failure_counts": dict(failures.most_common()), "failure_examples": examples,
        "status_counts": dict(Counter(r["status"] for r in records)),
        "mean_total_tokens": round(sum(r["total_tokens"] for r in records) / n, 1),
        "mean_elapsed_s": round(sum(r["elapsed_s"] for r in records) / n, 2),
        "multi_runs_with_2plus_tool_calls": (round(sum(len(r["tool_calls"]) >= 2 for r in multi) / len(multi), 3)
                                              if multi else None),
        "per_question": {qid: f"{sum(x['passed'] for x in rs)}/{len(rs)}" for qid, rs in by_q.items()},
    }


def summary_markdown(variant: str, model: str, s: dict) -> str:
    k = s["trials"]
    lines = [f"# Assignment 1 results: variant {variant}, model {model}", "",
             f"- Questions: {s['questions']}, trials each: {k}, total runs: {s['runs']}",
             f"- **pass@1 = {s['pass_at_1']:.3f}**, **pass^{k} = {s[f'pass_hat_{k}']:.3f}**",
             f"- Mean tokens per run: {s['mean_total_tokens']}, mean time per run: {s['mean_elapsed_s']} s",
             f"- Final statuses: {s['status_counts']}",
             f"- Multi-step questions with 2+ tool calls: {s['multi_runs_with_2plus_tool_calls']}", "",
             "## By question kind", "", f"| kind | questions | pass@1 | pass^{k} |", "|---|---|---|---|"]
    for kind, v in s["per_kind"].items():
        lines.append(f"| {kind} | {v['questions']} | {v['pass_at_1']} | {v[f'pass_hat_{k}']} |")
    lines += ["", "## Failure types (most common first)", "", "| type | count | example |", "|---|---|---|"]
    for ftype, cnt in s["failure_counts"].items():
        ex = s["failure_examples"][ftype]
        lines.append(f"| {ftype} | {cnt} | {ex['id']}: {ex['question']} -> {ex['answer'][:80]!r} |")
    lines += ["", "## Per question (passed/trials)", "", ", ".join(f"{q}: {v}" for q, v in s["per_question"].items())]
    return "\n".join(lines) + "\n"


def run_variant(variant, args, backend):
    out = Path(args.out) / variant
    out.mkdir(parents=True, exist_ok=True)
    questions = [q for q in QUESTIONS if not args.only or q["id"] in args.only.split(",")]
    expected = {q["id"]: (compute_expected(args.db, q["sql"]) if q["sql"] else None) for q in questions}

    with open(out / "questions_expected.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "kind", "question", "reference_sql", "expected_values"])
        for q in questions:
            w.writerow([q["id"], q["kind"], q["question"], q["sql"] or "",
                        json.dumps(expected[q["id"]]) if q["sql"] else "NOT ANSWERABLE"])

    records = []
    with open(out / "run_log.jsonl", "w", encoding="utf-8") as log:
        for q in questions:
            for trial in range(1, args.trials + 1):
                toolbox = Toolbox(args.db, sql_mode=args.sql_mode, backend=backend, model=args.model,
                                  hints=sql_hints(variant),
                                  gen_options={"temperature": 0, "num_ctx": 4096, "num_predict": 300})
                options = {"temperature": args.temperature, "seed": args.seed + trial, "num_ctx": 4096,
                           "num_predict": args.max_tokens}
                rec = run_agent(q["question"], backend, toolbox, args.model, variant=variant,
                                max_steps=args.max_steps, token_budget=args.budget, options=options)
                row = asdict(rec)
                passed, ftype = judge(row, q["kind"], expected[q["id"]])
                row.update(id=q["id"], kind=q["kind"], trial=trial, passed=passed, failure_type=ftype,
                           expected=expected[q["id"]], variant=variant, model=args.model, sql_mode=args.sql_mode)
                records.append(row)
                log.write(json.dumps(row, default=str) + "\n")
                log.flush()
                print(f"[{variant}] {q['id']} trial {trial}: {'PASS' if passed else 'FAIL ' + str(ftype)} "
                      f"({rec.status}, {len(rec.tool_calls)} tool calls, {rec.total_tokens} tokens)")
    summary = summarize(records, args.trials)
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out / "summary.md").write_text(summary_markdown(variant, args.model, summary), encoding="utf-8")
    return summary


def compare_markdown(summaries: dict, trials: int) -> str:
    names = list(summaries)
    lines = ["# Before / after", "", "| variant | pass@1 | pass^%d | mean tokens | mean time (s) |" % trials,
             "|---|---|---|---|---|"]
    for n in names:
        s = summaries[n]
        lines.append(f"| {n} | {s['pass_at_1']:.3f} | {s[f'pass_hat_{trials}']:.3f} | "
                     f"{s['mean_total_tokens']} | {s['mean_elapsed_s']} |")
    if len(names) >= 2:
        a, b = summaries[names[0]], summaries[names[-1]]
        lines += ["", f"Change {names[0]} -> {names[-1]}: pass@1 {b['pass_at_1'] - a['pass_at_1']:+.3f}, "
                      f"pass^{trials} {b[f'pass_hat_{trials}'] - a[f'pass_hat_{trials}']:+.3f}"]
    return "\n".join(lines) + "\n"


def main(argv=None, backend=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--variants", default="v1,v2", help="comma list of prompt variants (v1 baseline, v2 improved)")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--db", default=str(DEFAULT_DB))
    p.add_argument("--out", default="outputs/a1")
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--max-steps", type=int, default=6)
    p.add_argument("--budget", type=int, default=20000, help="token budget per run (prompt + completion, all steps)")
    p.add_argument("--max-tokens", type=int, default=400, help="max completion tokens per model call")
    p.add_argument("--temperature", type=float, default=0.3)
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--sql-mode", choices=["inline", "tool"], default="inline")
    p.add_argument("--only", default="", help="comma list of question ids, for quick tests")
    args = p.parse_args(argv)
    if not Path(args.db).exists():
        print("Building database:", build(args.db))
    backend = backend or OllamaBackend()
    summaries = {v: run_variant(v, args, backend) for v in args.variants.split(",")}
    text = compare_markdown(summaries, args.trials)
    Path(args.out).mkdir(parents=True, exist_ok=True)
    (Path(args.out) / "compare.md").write_text(text, encoding="utf-8")
    print("\n" + text)
    return summaries


if __name__ == "__main__":
    main()
