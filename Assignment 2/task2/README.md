# Task 2: Extract notices into a versioned JSON schema

```bash
ollama pull qwen2.5:3b
python -m unittest
python extract.py
python score.py
```

Run the commands inside this `task2` folder. Tests use a fake model and do not need Ollama.

## Files

| File | What it is |
|---|---|
| `notices.jsonl` | the notices, one per line: `{"id": ..., "text": ...}` |
| `answer_key.jsonl` | the correct fields for every notice, written by hand before running the model |
| `schema_v1.json` | the schema, with `"schema_version": 1` inside it |
| `lm.py` | Ollama client; every call is written to `outputs/ledger.csv` with tokens and cost |
| `validate.py` | parses the model output and checks it against the schema |
| `extract.py` | runs both methods, 3 runs each, on every notice |
| `score.py` | invalid rate, field accuracy and cost per run, then mean, min, max and stdev |
| `contract.py` | `is_compatible(old, new)`: additive change accepted, breaking change rejected |
| `test_task2.py`, `test_contract.py` | tests |

## Methods

* **prompt_only**: the prompt describes the JSON; the reply is parsed as it is.
* **grammar**: the same prompt, and the schema is passed as Ollama's `format`, so decoding follows the schema.

Same model, temperature 0.7, `num_predict` 200 for both. Run 1, 2 and 3 use seed 1, 2 and 3 (the same seed for both
methods in a run), so the three runs can differ and the spread means something.

## Outputs

`outputs/<method>_run<n>.jsonl` (raw output, parsed JSON, valid or not, errors, tokens, cost),
`outputs/ledger.csv`, `outputs/summary.md`, `outputs/summary.json`.
