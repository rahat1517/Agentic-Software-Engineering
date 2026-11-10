"""Turn results.csv into comparison.csv, summary.md/json, ratio_chart.svg and quality_check.csv.

    python -m a2_token_cost.analyze [--in outputs/a2]
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from html import escape
from pathlib import Path

from .stats import summarize
from .tokens import cost_usd

QUALITY_IDS = [1, 5, 15, 21, 32, 35, 38, 43, 44, 48]   # 10 pairs spread over the categories; change freely
COLORS = ["#2a6fdb", "#d9822b", "#2e9e6b", "#a64ca6", "#c0392b", "#7f8c8d"]


def _ratio(a, b):
    return None if b in (0, None) or a is None else a / b


def read_results(path) -> list:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["id"] = int(r["id"])
        for k in ("input_tokens", "output_tokens", "net_input_tokens", "truncated", "baseline_tokens"):
            r[k] = int(r[k])
        for k in ("cost_usd", "latency_s"):
            r[k] = float(r[k])
    return rows


def build_comparison(rows) -> list:
    by = {(r["id"], r["language"]): r for r in rows}
    out = []
    for pid in sorted({r["id"] for r in rows}):
        en, bn = by[(pid, "english")], by[(pid, "bangla")]
        out.append({
            "id": pid, "category": en["category"],
            "en_input_tokens": en["input_tokens"], "bn_input_tokens": bn["input_tokens"],
            "en_net_input_tokens": en["net_input_tokens"], "bn_net_input_tokens": bn["net_input_tokens"],
            "en_output_tokens": en["output_tokens"], "bn_output_tokens": bn["output_tokens"],
            "en_cost_usd": en["cost_usd"], "bn_cost_usd": bn["cost_usd"],
            "input_ratio": _ratio(bn["input_tokens"], en["input_tokens"]),
            "net_input_ratio": _ratio(bn["net_input_tokens"], en["net_input_tokens"]) if en["net_input_tokens"] > 0 else None,
            "output_ratio": _ratio(bn["output_tokens"], en["output_tokens"]),
            "cost_ratio": _ratio(bn["cost_usd"], en["cost_usd"]),
            "en_latency_s": en["latency_s"], "bn_latency_s": bn["latency_s"],
            "en_truncated": en["truncated"], "bn_truncated": bn["truncated"],
            "english": en["prompt"], "bangla": bn["prompt"]})
    return out


def _fmt(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}"


def chart_svg(comp, mean_ratio) -> str:
    W, H, L, R, T, B = 1000, 430, 60, 20, 50, 70
    ratios = [c["cost_ratio"] or 0 for c in comp]
    top = max(max(ratios), mean_ratio, 1) * 1.1
    cats = list(dict.fromkeys(c["category"] for c in comp))
    color = {c: COLORS[i % len(COLORS)] for i, c in enumerate(cats)}
    bw = (W - L - R) / len(comp)
    y = lambda v: T + (H - T - B) * (1 - v / top)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="11">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="{W/2}" y="24" text-anchor="middle" font-size="15" font-weight="bold">'
         "Bangla / English total cost ratio per prompt pair (hover a bar for details)</text>"]
    step = 1 if top <= 6 else 2
    for g in range(0, int(top) + 1, step):
        s.append(f'<line x1="{L}" x2="{W-R}" y1="{y(g)}" y2="{y(g)}" stroke="#e5e5e5"/>'
                 f'<text x="{L-6}" y="{y(g)+4}" text-anchor="end">{g}x</text>')
    for i, c in enumerate(comp):
        v = c["cost_ratio"] or 0
        x = L + i * bw
        tip = escape(f"pair {c['id']} ({c['category']}): cost x{v:.2f}, input x{_fmt(c['input_ratio'], 2)}, "
                     f"output x{_fmt(c['output_ratio'], 2)}")
        s.append(f'<rect x="{x+1:.1f}" y="{y(v):.1f}" width="{bw-2:.1f}" height="{y(0)-y(v):.1f}" '
                 f'fill="{color[c["category"]]}"><title>{tip}</title></rect>')
        if i % 5 == 4 or i == 0:
            s.append(f'<text x="{x+bw/2:.1f}" y="{H-B+14}" text-anchor="middle">{c["id"]}</text>')
    s.append(f'<line x1="{L}" x2="{W-R}" y1="{y(1)}" y2="{y(1)}" stroke="black" stroke-dasharray="4 3"/>'
             f'<text x="{W-R}" y="{y(1)-4}" text-anchor="end">1x = same cost</text>')
    s.append(f'<line x1="{L}" x2="{W-R}" y1="{y(mean_ratio)}" y2="{y(mean_ratio)}" stroke="#c0392b"/>'
             f'<text x="{L+4}" y="{y(mean_ratio)-4}" fill="#c0392b">mean {mean_ratio:.2f}x</text>')
    s.append(f'<text x="{W/2}" y="{H-B+34}" text-anchor="middle">pair id</text>')
    for i, c in enumerate(cats):
        lx = L + i * 150
        s.append(f'<rect x="{lx}" y="{H-24}" width="12" height="12" fill="{color[c]}"/>'
                 f'<text x="{lx+16}" y="{H-14}">{escape(c)}</text>')
    s.append("</svg>")
    return "\n".join(s)


def analyze(results_path, out_dir, baseline_path=None) -> dict:
    out = Path(out_dir)
    rows = read_results(results_path)
    comp = build_comparison(rows)
    fields = [k for k in comp[0] if k not in ("english", "bangla")] + ["english", "bangla"]
    with open(out / "comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(comp)

    en = [r for r in rows if r["language"] == "english"]
    bn = [r for r in rows if r["language"] == "bangla"]
    tot = lambda rs, k: sum(r[k] for r in rs)
    totals = {"input_tokens": (tot(en, "input_tokens"), tot(bn, "input_tokens")),
              "net_input_tokens": (tot(en, "net_input_tokens"), tot(bn, "net_input_tokens")),
              "output_tokens": (tot(en, "output_tokens"), tot(bn, "output_tokens")),
              "cost_usd": (sum(cost_usd(r["input_tokens"], r["output_tokens"]) for r in en),
                           sum(cost_usd(r["input_tokens"], r["output_tokens"]) for r in bn)),
              "mean_latency_s": (statistics.mean(r["latency_s"] for r in en), statistics.mean(r["latency_s"] for r in bn)),
              "truncated_answers": (tot(en, "truncated"), tot(bn, "truncated"))}
    spread = {k: summarize([c[k] for c in comp]) for k in ("input_ratio", "net_input_ratio", "output_ratio", "cost_ratio")}
    cats = defaultdict(list)
    for c in comp:
        cats[c["category"]].append(c)
    per_cat = sorted(({"category": k, "pairs": len(v),
                       "mean_input_ratio": statistics.mean(x["input_ratio"] for x in v),
                       "mean_output_ratio": statistics.mean(x["output_ratio"] for x in v if x["output_ratio"]),
                       "mean_cost_ratio": statistics.mean(x["cost_ratio"] for x in v)} for k, v in cats.items()),
                     key=lambda d: -d["mean_cost_ratio"])
    ranked = sorted(comp, key=lambda c: c["cost_ratio"])
    summary = {"totals": totals, "ratio_of_totals": {k: (v[1] / v[0] if v[0] else None) for k, v in totals.items()},
               "spread": spread, "per_category": per_cat,
               "lowest_cost_ratio_pairs": [c["id"] for c in ranked[:3]],
               "highest_cost_ratio_pairs": [c["id"] for c in ranked[-3:][::-1]]}
    if baseline_path and Path(baseline_path).exists():
        summary["baseline"] = json.loads(Path(baseline_path).read_text())
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "ratio_chart.svg").write_text(chart_svg(comp, spread["cost_ratio"]["mean"]), encoding="utf-8")

    md = ["# Assignment 2 measured results", ""]
    if "baseline" in summary:
        b = summary["baseline"]
        md += [f"Model `{b['model']}`, options {b['options']}, fixed system prompt, template+system baseline = "
               f"**{b['baseline_tokens']} input tokens**, fresh state per call = {b['fresh_state_per_call']}.", ""]
    md += ["## Totals (50 pairs)", "", "| measure | English | Bangla | Bangla / English |", "|---|---|---|---|"]
    for k, (e, b_) in totals.items():
        md.append(f"| {k} | {_fmt(e, 4) if isinstance(e, float) else e} | {_fmt(b_, 4) if isinstance(b_, float) else b_} | "
                  f"{_fmt(summary['ratio_of_totals'][k], 3)} |")
    md += ["", "## Per-pair ratio spread (Bangla / English)", "",
           "| ratio | mean | median | min | max | 95% bootstrap CI of mean |", "|---|---|---|---|---|---|"]
    for k, s in spread.items():
        md.append(f"| {k} | {s['mean']:.3f} | {s['median']:.3f} | {s['min']:.3f} | {s['max']:.3f} | "
                  f"[{s['ci95_low']:.3f}, {s['ci95_high']:.3f}] |")
    md += ["", "## By category (largest cost gap first)", "", "| category | pairs | mean input ratio | mean output ratio | mean cost ratio |",
           "|---|---|---|---|---|"]
    for c in per_cat:
        md.append(f"| {c['category']} | {c['pairs']} | {c['mean_input_ratio']:.2f} | {c['mean_output_ratio']:.2f} | {c['mean_cost_ratio']:.2f} |")
    md += ["", "## Candidates for the 'surprising ratio' case", ""]
    for pid in summary["highest_cost_ratio_pairs"] + summary["lowest_cost_ratio_pairs"]:
        c = next(x for x in comp if x["id"] == pid)
        md.append(f"- pair {pid} ({c['category']}): input x{_fmt(c['input_ratio'], 2)}, output x{_fmt(c['output_ratio'], 2)}, "
                  f"cost x{_fmt(c['cost_ratio'], 2)}. EN: {c['english'][:70]!r}")
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    by = {(r["id"], r["language"]): r for r in rows}
    with open(out / "quality_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "english_prompt", "english_output", "bangla_prompt", "bangla_output",
                    "bangla_as_correct_and_useful (yes/no)", "your_comment"])
        for pid in QUALITY_IDS:
            if (pid, "english") in by:
                e, b_ = by[(pid, "english")], by[(pid, "bangla")]
                w.writerow([pid, e["prompt"], e["output"], b_["prompt"], b_["output"], "", ""])
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--in", dest="indir", default="outputs/a2")
    args = p.parse_args(argv)
    d = Path(args.indir)
    s = analyze(d / "results.csv", d, d / "baseline.json")
    print((d / "summary.md").read_text(encoding="utf-8"))
    return s


if __name__ == "__main__":
    main()
