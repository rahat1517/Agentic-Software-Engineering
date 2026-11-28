# AI-assistant use log

A coding assistant (Claude Code) wrote the code in this folder. I reviewed it before committing.

| What it wrote | Test that proves it | What I reviewed |
|---|---|---|
| `task1/build_db.py`: seeded SQLite database with 4 tables | `task1/test_build_db.py` | <write what you checked> |
| `task1/safe_sql.py`: read-only SELECT executor with row limit | `task1/test_safe_sql.py` | <write what you checked> |
| `task1/tools.py`: `get_schema` and `run_sql` tools | `task1/test_tools.py` | <write what you checked> |
| `task1/agent.py`, `task1/prompts.py`, `task1/lm.py`: agent loop with step cap, token budget and status | `task1/test_agent.py` | <write what you checked> |
| `task1/questions.py`, `task1/checker.py`, `task1/evaluate.py`: question set, answer checker, evaluation | `task1/test_checker.py` | <write what you checked> |
| `task2/tokens.py`, `task2/lm.py`: token counting and cost | `task2/test_task2.py` (`TestTokens`) | <write what you checked> |
| `task2/runner.py`, `task2/analyze.py`: runner and comparison | `task2/test_task2.py` (`TestAnalyze`) | <write what you checked> |
| `task2/dataset.tsv`: 50 English and Bangla pairs, Bangla drafted by AI | `task2/test_task2.py` (`TestDataset`) | <confirm you read every pair> |
