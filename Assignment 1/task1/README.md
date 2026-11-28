# Task 1: SQL calculation agent

Model: `qwen2.5:3b` through Ollama. Python 3.9+ standard library only.

## Run

```bash
ollama pull qwen2.5:3b
python -m unittest
python evaluate.py --variant v1
python evaluate.py --variant v2
```

Run the commands inside this `task1` folder. Tests do not need Ollama.

## Files

| File | What it does |
|---|---|
| `build_db.py` | creates `shop.db` (customers, products, orders, order_items) from seed 42 |
| `safe_sql.py` | read-only SQL executor: one SELECT only, read-only mode, 50-row limit |
| `tools.py` | tools: `get_schema`, `run_sql` |
| `prompts.py` | system prompt for `v1` (basic) and `v2` (with rules and one example) |
| `agent.py` | the agent loop: step cap 6, token budget 20000, status `ok`, `step_cap`, `budget` or `error` |
| `lm.py` | small Ollama client |
| `questions.py` | 21 questions with reference SQL |
| `checker.py` | checks an answer against the expected value |
| `evaluate.py` | runs every question 3 times and writes the outputs |
| `test_*.py` | tests |

## Design choice for SQL generation

The schema is in the system prompt and the agent writes the SQL itself as the argument of `run_sql`.
This needs only one model call per step, and the model sees the real column names.

## Outputs

`outputs/<variant>/` gets `questions_expected.csv`, `run_log.jsonl` (one record per run), `summary.json` and
`summary.md` (pass@1, pass^3, failure types with examples).
