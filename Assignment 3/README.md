# Assignment 3: three-tool notice agent

Python 3.9+ standard library. Model: `qwen2.5:3b` through Ollama. Corpus: `notices.jsonl`, 50 notices.

## Setup and commands

```bash
ollama pull qwen2.5:3b
python -m unittest -v
python evaluate.py
```

* `python -m unittest -v` runs every test with a scripted model, no network and no model needed.
  The three required tests alone: `python -m unittest -v test_agent.TestRequiredCases`
* `python evaluate.py` runs 20 tasks x 3 fresh trials = 60 attempts on the local model and writes
  `outputs/runs.jsonl`, `outputs/summary.json` and `outputs/summary.md`.
* Coverage (needs `pip install coverage`): `python -m coverage run -m unittest` then `python -m coverage report`.
  Result: 100% of lines and branches.

## Files

| File | What it is |
|---|---|
| `notices.jsonl` | the corpus: `id`, `title`, `category`, `published`, `text` |
| `tools.py` | the three tools and their contracts |
| `loop.py` | the agent loop |
| `lm.py` | Ollama model (`ollama_model`) and the cost function |
| `tasks.py` | 20 tasks with expected answers |
| `graders.py` | code graders: one pass or fail verdict and a reason per trial |
| `evaluate.py` | runs all 60 attempts and writes the records and summary |
| `test_*.py` | tests |

## Tool contracts

| Tool | Arguments | Result |
|---|---|---|
| `search_notices` | `query` (string, required) | `{"ok": true, "query": ..., "results": [{"id", "title"}]}`, at most 10. A notice matches when its title or text contains every word of the query. |
| `get_notice` | `notice_id` (string, required) | `{"ok": true, "id", "title", "category", "published", "text"}`, or `{"ok": false, "error": "notice_not_found", "message": ...}` |
| `list_notices` | `limit` (integer, required), `category` (string, optional) | `{"ok": true, "category": ..., "results": [{"id", "title"}]}`; `limit` is kept between 1 and 20 |

Categories: exam, holiday, fee, event, class, library, scholarship, admission.

## The loop (`loop.py`)

* The model gets the system prompt (tool list and JSON format) and the task. It must reply with one JSON object:
  `{"tool": name, "args": {...}}` or `{"final": "answer"}`.
* The reply is checked: valid JSON, a registered tool, all required arguments, no unknown arguments, right types.
  Only then the tool runs. Any problem ends the run with `malformed_reply`.
* The tool result goes back to the model as `OBSERVATION call_<n>: {...}`. A tool exception becomes an observation:
  `TimeoutError` gives `{"ok": false, "error": "timeout"}`, any other exception gives `"error": "tool_error"`.
* Every model request is one step, also the one that gives the final answer. `max_steps` (default 6) is the cap.
* Statuses: `completed`, `malformed_reply`, `step_limit`.
* The model is a parameter (`run_agent(prompt, model, tools)`), so tests pass a scripted model and evaluation
  passes `lm.ollama_model`.

## Run records (`outputs/runs.jsonl`)

One line per attempt: `task_id`, `run_id`, `trial`, `status`, `final_answer`, `steps`, `tool_calls`,
`tokens` (`input`, `output`), `cost_usd`, `wall_clock_ms`, `trace`, `passed`, `reason`.
The trace has one entry per model step: the model reply, then the tool call with `call_id`, arguments and
observation, or the final answer, or the error.

Token and cost policy: tokens are Ollama's `prompt_eval_count` and `eval_count`, summed over all model calls.
Cost uses the Class 1 prices ($0.15 per million input, $0.60 per million output tokens). If any call has no count,
the tokens and cost of that attempt are `null`, and the total cost in the summary is `null`.

## Evaluation

* 20 tasks: direct lookup (3), search by topic (3), list by category (1), deadline among several dates (8),
  deadline (2), absent deadline (3). Expected answers are only in `tasks.py`, never in the prompt.
* Every trial gets a new conversation and a fresh copy of the corpus.
* Graders: `date` (exactly the expected YYYY-MM-DD date; a publication or event date fails), `no_deadline`
  (no date and says there is no deadline), `ids` (exactly the expected notice IDs), `text` (contains the expected
  text).
* Metrics: pass@3 = tasks with at least one pass / 20, pass^3 = tasks with three passes / 20,
  per-trial pass rate = passes / 60. The summary also has failure reasons, median and p95 time, total cost, the model,
  settings, system prompt and the corpus version (sha256 of `notices.jsonl`).
