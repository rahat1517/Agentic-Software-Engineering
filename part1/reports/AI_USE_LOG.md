# AI-assistant use log (three lines per piece)

Rule reminder: you write or approve the test first, and you review the code. Fill the last column yourself after you
have read and run it. A line you have not reviewed should not be signed off.

| Piece | What the assistant wrote | Which test proves it | What I reviewed (fill in) |
|---|---|---|---|
| `safe_sql.py` | read-only executor, 4 protection layers | `tests/test_safe_sql.py` (12 tests) | |
| `build_db.py` | seeded 4-table database | `tests/test_build_db.py` | |
| `agent.py`, `tools.py` | JSON-protocol loop, step/token caps, tools | `tests/test_agent.py` (13 tests) | |
| `checker.py`, `questions.py`, `evaluate.py` | independent expected answers, judge, pass@1/pass^3 | `tests/test_checker_and_pipeline.py` | |
| `tokens.py`, `stats.py` | token meter, baseline, cache guard, cost, bootstrap | `tests/test_a2.py` | |
| `runner.py`, `analyze.py` | runner, comparison, chart, quality sheet | `tests/test_a2.py::EndToEndTests` | |
| `dataset.tsv` | 50 aligned English/Bangla pairs | `tests/test_a2.py::DatasetTests` (structure only) | I read all 50 Bangla prompts: yes / no |

Honest note: the tests were written together with the code in one session, not strictly red-first. If your instructor
requires red-first evidence, delete a module, watch its tests fail, then restore it, and record that here.
