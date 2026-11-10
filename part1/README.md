# Agentic Software Engineering, Part 1: both assignments

Python 3.9+ and the standard library only (no pip install). Model: **qwen2.5:3b** through Ollama (record the exact tag
you used in your reports; a larger model works with `--model`).

## Reproduce everything (4 commands + one model pull)

```bash
ollama pull qwen2.5:3b && ollama serve &          # once; skip `serve` if Ollama already runs
python -m unittest discover -s tests               # 45 tests, no Ollama needed (fake backends)
python -m a1_sql_agent.evaluate --variants v1,v2   # Assignment 1: builds data/shop.db, 21 questions x 3 trials x 2 variants
python -m a2_token_cost.runner                     # Assignment 2: 100 calls
python -m a2_token_cost.analyze                    # Assignment 2: tables, ratios, chart
```

Everything lands in `outputs/`:

| Assignment | File | What it is |
|---|---|---|
| 1 | `outputs/a1/<variant>/run_log.jsonl` | one record per run: question, tool calls, SQL written, final answer, status, tokens, time |
| 1 | `outputs/a1/<variant>/questions_expected.csv` | question set with reference SQL and expected values |
| 1 | `outputs/a1/<variant>/summary.md` / `summary.json` | pass@1, pass^3, failure types with examples |
| 1 | `outputs/a1/compare.md` | before/after table for the improvement |
| 2 | `outputs/a2/results.csv` | one row per call (id, language, prompt, output, input_tokens, output_tokens, cost_usd, latency_s + extras) |
| 2 | `outputs/a2/comparison.csv` | one row per pair with token counts and ratios |
| 2 | `outputs/a2/summary.md`, `ratio_chart.svg`, `quality_check.csv` | measures table, chart, the 10-pair quality sheet to fill in |

## Layout

```
agentlab/lm.py            Ollama client (chat, unload) returning Ollama's own token counts
a1_sql_agent/             build_db.py (seeded DB) · safe_sql.py (read-only executor) · tools.py · prompts.py
                          agent.py (the loop) · questions.py · checker.py · evaluate.py
a2_token_cost/            dataset.tsv (50 aligned pairs) · tokens.py · runner.py · analyze.py · stats.py
tests/                    unittest suite with fake backends
reports/                  REPORT_A1.md, REPORT_A2.md (fill in with your measured numbers), AI_USE_LOG.md
data/shop.db              the database built by build_db.py (rebuild: python -m a1_sql_agent.build_db)
```

## Assignment 1 in brief

* **Protocol.** The model replies with one JSON object per turn: `{"tool": ..., "args": {...}}` or `{"final": "..."}`
  (Ollama `format: json`). Tools: `get_schema`, `run_sql`, `calculator` (+ `generate_sql` with `--sql-mode tool`).
* **SQL generation design.** Default: schema in the system prompt, the agent writes SQL as the `run_sql` argument
  (one model call per step). `--sql-mode tool` adds a separate `generate_sql` tool with its own model call.
* **Loop controls.** `--max-steps 6`, `--budget 20000` tokens, statuses `ok | step_cap | budget | error`.
* **Safety.** Single `SELECT` (or `WITH ... SELECT`) only, no comments, write/DDL/PRAGMA/ATTACH keywords rejected,
  database opened `mode=ro`, `PRAGMA query_only`, SQLite authorizer, 50-row limit, work cap on runaway queries.
* **Variants.** `v1` = baseline prompt, `v2` = adds SQL hints, an unanswerable-question rule and one few-shot example.
  Run both to get the before/after numbers.
* **Metrics.** pass@1 = share of all runs that pass. pass^3 = share of questions where all 3 trials pass.

## Assignment 2 in brief

* `dataset.tsv`: 50 aligned pairs, 6 categories (question, instruction, explanation, arithmetic, summarise, long).
  Numbers are written with Western digits in both languages so that digit choice does not distort the comparison.
* **Template overhead:** one fixed system prompt for all calls; the template + system overhead is measured once with the
  prompt "." (`baseline.json`) and reported as *net* input tokens as well as gross.
* **Caching:** the model is unloaded before every call (fresh state). As a safety net, a count that is missing or below
  the baseline is treated as a cache hit and retried; if it persists the run stops rather than record a wrong number.
  Use `--no-unload` for speed, which relies on that safety net only.
* **Same settings for both languages:** temperature 0, seed 42, `num_predict` 256, `num_ctx` 4096, same system prompt,
  no "answer in the same language" instruction. Answers cut by `num_predict` are flagged in the `truncated` column.
* **Latency** excludes model-load time (`total_duration - load_duration`).

## Limits to state in your report

* The "unanswerable" check in Assignment 1 looks for refusal phrases; the numeric check accepts a number found anywhere
  in the answer within 0.5%. Both are simple on purpose and can be fooled; say so.
* Bangla pairs were written by an AI assistant: **you must read every pair and say you reviewed them** (assignment rule).
* Do not copy numbers from anywhere except your own `outputs/` files.
