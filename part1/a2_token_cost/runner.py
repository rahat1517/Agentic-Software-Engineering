"""Send all 50 English and 50 Bangla prompts with identical settings and record every call.

    python -m a2_token_cost.runner [--model qwen2.5:3b] [--out outputs/a2] [--no-unload]
Writes outputs/a2/results.csv and outputs/a2/baseline.json
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from agentlab.lm import DEFAULT_MODEL, OllamaBackend

from .dataset import DEFAULT_PATH, load_dataset
from .tokens import DEFAULT_OPTIONS, SYSTEM_PROMPT, TokenMeter, cost_usd

COLUMNS = ["id", "language", "prompt", "output", "input_tokens", "output_tokens", "cost_usd", "latency_s",
           "category", "baseline_tokens", "net_input_tokens", "truncated", "done_reason", "cache_retries"]
LANGUAGES = (("english", "english"), ("bangla", "bangla"))


def run(rows, meter: TokenMeter, on_row=None) -> list:
    base = meter.baseline()
    results = []
    for r in rows:
        for language, column in LANGUAGES:       # English then Bangla for each pair, so drift hits both equally
            m = meter.measure(r[column])
            results.append({
                "id": r["id"], "language": language, "prompt": r[column], "output": m.output,
                "input_tokens": m.input_tokens, "output_tokens": m.output_tokens,
                "cost_usd": f"{cost_usd(m.input_tokens, m.output_tokens):.8f}",
                "latency_s": f"{m.latency_s:.3f}", "category": r["category"], "baseline_tokens": base,
                "net_input_tokens": m.input_tokens - base, "truncated": int(m.truncated),
                "done_reason": m.done_reason or "", "cache_retries": m.cache_retries})
            if on_row:
                on_row(results[-1])
    return results


def write_results(results, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(results)


def main(argv=None, backend=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--dataset", default=str(DEFAULT_PATH))
    p.add_argument("--out", default="outputs/a2")
    p.add_argument("--no-unload", action="store_true",
                   help="faster, but relies on the cache-detection retry instead of a fresh state per call")
    args = p.parse_args(argv)
    meter = TokenMeter(backend or OllamaBackend(), args.model, fresh=not args.no_unload)
    rows = load_dataset(args.dataset)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    try:
        results = run(rows, meter, on_row=lambda r: print(f"pair {r['id']:>2} {r['language']:<8} "
                                                          f"in={r['input_tokens']:>4} out={r['output_tokens']:>4}"))
    finally:
        write_results(results, out / "results.csv")   # partial results are kept if the run is interrupted
    (out / "baseline.json").write_text(json.dumps({
        "model": args.model, "system_prompt": SYSTEM_PROMPT, "options": DEFAULT_OPTIONS,
        "baseline_tokens": meter.baseline(), "fresh_state_per_call": not args.no_unload}, indent=2), encoding="utf-8")
    print(f"Wrote {len(results)} rows to {out / 'results.csv'}")
    return results


if __name__ == "__main__":
    main()
