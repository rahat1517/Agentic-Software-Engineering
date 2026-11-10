# Assignment 1 report: SQL calculation agent

Model: `qwen2.5:3b` via Ollama <edit if different> · Python <version> · date <date>

## Architecture

```
question ──► agent loop (agent.py, max 6 steps, 20k-token budget)
              │  system prompt = protocol + tool list + DB schema (+ v2 hints)
              ▼
        model (Ollama, JSON mode) ── {"tool","args"} ──► Toolbox ──► get_schema | run_sql | calculator
              ▲                                              │              (run_sql -> safe_sql.py: 1 SELECT,
              └────── "TOOL RESULT ..." (errors included) ◄──┘               read-only DB, row limit)
        {"final": "..."} ──► status ok  (else step_cap | budget | error)
```

Design choice for SQL generation: <keep or edit> the schema is in the prompt and the agent writes the SQL as the
`run_sql` argument, because it needs one model call per step instead of two. `--sql-mode tool` implements the
alternative (`generate_sql` tool with its own call). <If you ran it, add the numbers.>

Database: SQLite, seed 42: customers 40, products 25, orders 300, order_items 933 rows.
Safety: tests in `tests/test_safe_sql.py` show DROP, DELETE, UPDATE, INSERT, CREATE, ALTER, PRAGMA, ATTACH, multiple
statements and comments are refused and the data stays unchanged.

## Results (from `outputs/a1/*/summary.md`)

| variant | pass@1 | pass^3 | mean tokens | mean time (s) |
|---|---|---|---|---|
| v1 baseline | <fill> | <fill> | <fill> | <fill> |
| v2 improved | <fill> | <fill> | <fill> | <fill> |

By kind (from summary.md): <paste the per-kind table>.
Multi-step questions with 2+ tool calls: <fill>.

## Three most common failure types (v1 and/or v2)

Use the "Failure types" table in `summary.md`; the example column gives one case each. Write 2 to 3 sentences per type:
what the model did, why you think it happened, and the run-log line that shows it. Type names produced by the code:
`wrong_sql_logic`, `sql_error`, `misreported_result`, `fabricated_answer`, `false_refusal`, `no_tool_used`,
`bad_json`, `loop_limit`, `backend_error`.

1. <type, count, example question, what went wrong>
2. <...>
3. <...>

## One improvement with before/after numbers

Change v1 -> v2: SQL hints (revenue formula, join keys, date handling, `100.0` for percentages), a rule to say "the
database does not contain this" instead of inventing a number, one few-shot example that is not in the test set.
Before: pass@1 <fill>, pass^3 <fill>. After: pass@1 <fill>, pass^3 <fill>. Which question kinds changed: <fill>.
Be honest if the change did not help or hurt something.

## Limits

* 21 questions x 3 trials is a small sample; differences of a few runs are noise.
* Answer check = number within 0.5% (or name present) anywhere in the answer; refusal check = phrase list.
* Temperature 0.3 with seeds 1001 to 1003 gives the 3 trials.

## Bonus (optional)

Run `--model <larger model>` on the same questions and add a row to the table.
