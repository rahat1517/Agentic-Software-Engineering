# Task 2: English vs Bangla token cost

Model: `qwen2.5:3b` through Ollama. Python 3.9+ standard library only.

## Run

```bash
ollama pull qwen2.5:3b
python -m unittest
python runner.py
python analyze.py
```

Run the commands inside this `task2` folder. Tests use a fake backend and do not need Ollama.

## Files

| File | What it does |
|---|---|
| `dataset.tsv` | 50 aligned English and Bangla pairs (`id`, `category`, `english`, `bangla`) |
| `lm.py` | small Ollama client |
| `tokens.py` | reads `prompt_eval_count` and `eval_count`, computes the cost |
| `runner.py` | sends all 100 prompts with the same settings and saves `results.csv` |
| `analyze.py` | makes `comparison.csv`, `summary.md`, `ratio_chart.svg` and `quality_check.csv` |
| `test_task2.py` | tests |

## Settings

* Same system prompt for both languages, temperature 0, seed 42, `num_predict` 256, `num_ctx` 4096.
* Prices: $0.15 per million input tokens, $0.60 per million output tokens.
* Template overhead: the same system prompt is used for every call, and the prompt `.` is sent once to measure the
  baseline. It is saved in `outputs/baseline.json`.
* Prompt cache: every call uses `keep_alive: 0`, so the model is unloaded after each call and the next call starts
  fresh.
* `truncated` is `True` when the answer was cut by `num_predict`.
