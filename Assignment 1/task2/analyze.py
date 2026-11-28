import csv
import json
import os
import random
import statistics

COMPARISON_COLUMNS = ["id", "category", "english_input", "bangla_input", "input_ratio",
                      "english_output", "bangla_output", "output_ratio",
                      "english_cost", "bangla_cost", "cost_ratio"]
QUALITY_IDS = ["1", "6", "11", "16", "21", "26", "31", "36", "41", "46"]


def load_results(path):
    with open(path, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def safe_ratio(top, bottom):
    if bottom == 0:
        return 0.0
    return top / bottom


def make_comparison(results):
    by_id = {}
    for row in results:
        by_id.setdefault(row["id"], {})[row["language"]] = row

    comparison = []
    for pair_id in sorted(by_id, key=int):
        english = by_id[pair_id]["english"]
        bangla = by_id[pair_id]["bangla"]
        english_input = int(english["input_tokens"])
        bangla_input = int(bangla["input_tokens"])
        english_output = int(english["output_tokens"])
        bangla_output = int(bangla["output_tokens"])
        english_cost = float(english["cost_usd"])
        bangla_cost = float(bangla["cost_usd"])
        comparison.append({
            "id": pair_id,
            "category": english["category"],
            "english_input": english_input,
            "bangla_input": bangla_input,
            "input_ratio": round(safe_ratio(bangla_input, english_input), 3),
            "english_output": english_output,
            "bangla_output": bangla_output,
            "output_ratio": round(safe_ratio(bangla_output, english_output), 3),
            "english_cost": english_cost,
            "bangla_cost": bangla_cost,
            "cost_ratio": round(safe_ratio(bangla_cost, english_cost), 3),
        })
    return comparison


def bootstrap_interval(values, rounds=2000, seed=42):
    rng = random.Random(seed)
    means = []
    for _ in range(rounds):
        sample = [rng.choice(values) for _ in values]
        means.append(sum(sample) / len(sample))
    means.sort()
    low = means[int(0.025 * rounds)]
    high = means[int(0.975 * rounds) - 1]
    return low, high


def spread(values):
    low, high = bootstrap_interval(values)
    return {
        "mean": round(statistics.mean(values), 3),
        "median": round(statistics.median(values), 3),
        "min": round(min(values), 3),
        "max": round(max(values), 3),
        "ci95_low": round(low, 3),
        "ci95_high": round(high, 3),
    }


def totals(results, language):
    rows = [row for row in results if row["language"] == language]
    return {
        "input_tokens": sum(int(row["input_tokens"]) for row in rows),
        "output_tokens": sum(int(row["output_tokens"]) for row in rows),
        "cost_usd": sum(float(row["cost_usd"]) for row in rows),
        "mean_latency_s": statistics.mean(float(row["latency_s"]) for row in rows),
        "truncated": sum(1 for row in rows if row["truncated"] == "True"),
    }


def category_ratios(comparison):
    groups = {}
    for row in comparison:
        groups.setdefault(row["category"], []).append(row["input_ratio"])
    return {category: round(statistics.mean(values), 3) for category, values in groups.items()}


def make_chart(category_values, path):
    width = 600
    bar_height = 30
    gap = 12
    left = 110
    top = 40
    height = top + len(category_values) * (bar_height + gap) + 20
    biggest = max(category_values.values())
    scale = (width - left - 60) / biggest

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="' + str(width) + '" height="' + str(height) + '">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<text x="10" y="24" font-family="sans-serif" font-size="16">'
             'Mean Bangla / English input token ratio by category</text>']
    y = top
    for category, value in sorted(category_values.items(), key=lambda pair: -pair[1]):
        bar_width = value * scale
        parts.append('<text x="10" y="' + str(y + 20) + '" font-family="sans-serif" font-size="13">'
                     + category + '</text>')
        parts.append('<rect x="' + str(left) + '" y="' + str(y) + '" width="' + str(round(bar_width, 1))
                     + '" height="' + str(bar_height) + '" fill="#4a7ab5"/>')
        parts.append('<text x="' + str(round(left + bar_width + 6, 1)) + '" y="' + str(y + 20)
                     + '" font-family="sans-serif" font-size="13">' + str(value) + '</text>')
        y += bar_height + gap
    one_x = left + scale
    parts.append('<line x1="' + str(round(one_x, 1)) + '" y1="' + str(top - 5) + '" x2="' + str(round(one_x, 1))
                 + '" y2="' + str(y) + '" stroke="red" stroke-dasharray="4"/>')
    parts.append('</svg>')

    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(parts))


def write_quality_sheet(results, path):
    by_key = {(row["id"], row["language"]): row for row in results}
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "category", "english_prompt", "english_output", "bangla_prompt", "bangla_output",
                         "bangla_as_good_yes_no", "note"])
        for pair_id in QUALITY_IDS:
            if (pair_id, "english") not in by_key:
                continue
            english = by_key[(pair_id, "english")]
            bangla = by_key[(pair_id, "bangla")]
            writer.writerow([pair_id, english["category"], english["prompt"], english["output"],
                             bangla["prompt"], bangla["output"], "", ""])


def write_summary(english, bangla, input_spread, cost_spread, categories, comparison, baseline, path):
    def line(name, en_value, bn_value):
        return "| " + name + " | " + str(round(en_value, 6)) + " | " + str(round(bn_value, 6)) + " | " \
               + str(round(safe_ratio(bn_value, en_value), 3)) + " |"

    biggest = max(comparison, key=lambda row: row["input_ratio"])
    smallest = min(comparison, key=lambda row: row["input_ratio"])
    lines = [
        "# Task 2 results",
        "",
        "Template and system prompt baseline: " + str(baseline) + " input tokens.",
        "",
        "## Totals",
        "",
        "| measure | English | Bangla | Bangla / English |",
        "|---|---|---|---|",
        line("input tokens", english["input_tokens"], bangla["input_tokens"]),
        line("output tokens", english["output_tokens"], bangla["output_tokens"]),
        line("cost (USD)", english["cost_usd"], bangla["cost_usd"]),
        line("mean latency (s)", english["mean_latency_s"], bangla["mean_latency_s"]),
        line("truncated answers", english["truncated"], bangla["truncated"]),
        "",
        "## Spread of the per-pair ratio",
        "",
        "| ratio | mean | median | min | max | 95% interval |",
        "|---|---|---|---|---|---|",
    ]
    for name, values in [("input tokens", input_spread), ("total cost", cost_spread)]:
        lines.append("| " + name + " | " + str(values["mean"]) + " | " + str(values["median"]) + " | "
                     + str(values["min"]) + " | " + str(values["max"]) + " | "
                     + str(values["ci95_low"]) + " to " + str(values["ci95_high"]) + " |")
    lines += ["", "## Mean input ratio by category", "", "| category | input ratio |", "|---|---|"]
    for category, value in sorted(categories.items(), key=lambda pair: -pair[1]):
        lines.append("| " + category + " | " + str(value) + " |")
    lines += [
        "",
        "Highest input ratio: pair " + biggest["id"] + " (" + biggest["category"] + "), "
        + str(biggest["input_ratio"]),
        "",
        "Lowest input ratio: pair " + smallest["id"] + " (" + smallest["category"] + "), "
        + str(smallest["input_ratio"]),
    ]
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def main(folder="outputs"):
    results = load_results(os.path.join(folder, "results.csv"))
    with open(os.path.join(folder, "baseline.json"), encoding="utf-8") as file:
        baseline = json.load(file)["baseline_input_tokens"]

    comparison = make_comparison(results)
    with open(os.path.join(folder, "comparison.csv"), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COMPARISON_COLUMNS)
        writer.writeheader()
        writer.writerows(comparison)

    english = totals(results, "english")
    bangla = totals(results, "bangla")
    input_spread = spread([row["input_ratio"] for row in comparison])
    cost_spread = spread([row["cost_ratio"] for row in comparison])
    categories = category_ratios(comparison)

    make_chart(categories, os.path.join(folder, "ratio_chart.svg"))
    write_quality_sheet(results, os.path.join(folder, "quality_check.csv"))
    write_summary(english, bangla, input_spread, cost_spread, categories, comparison, baseline,
                  os.path.join(folder, "summary.md"))
    print("Input token ratio (total): " + str(round(safe_ratio(bangla["input_tokens"], english["input_tokens"]), 3)))
    print("Cost ratio (total): " + str(round(safe_ratio(bangla["cost_usd"], english["cost_usd"]), 3)))


if __name__ == "__main__":
    main()
