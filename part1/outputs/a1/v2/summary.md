# Assignment 1 results: variant v2, model qwen2.5:3b

- Questions: 21, trials each: 3, total runs: 63
- **pass@1 = 0.317**, **pass^3 = 0.190**
- Mean tokens per run: 4787.9, mean time per run: 85.76 s
- Final statuses: {'step_cap': 36, 'ok': 27}
- Multi-step questions with 2+ tool calls: 1.0

## By question kind

| kind | questions | pass@1 | pass^3 |
|---|---|---|---|
| simple | 4 | 0.5 | 0.25 |
| join | 4 | 0.333 | 0.25 |
| grouping | 3 | 0.778 | 0.667 |
| calculation | 4 | 0.083 | 0.0 |
| multi | 3 | 0.0 | 0.0 |
| unanswerable | 3 | 0.222 | 0.0 |

## Failure types (most common first)

| type | count | example |
|---|---|---|
| loop_limit | 36 | q01: How many customers are there? -> '' |
| fabricated_answer | 4 | q19: What is the total profit across all orders? -> 'The total profit across all orders is 242602.24.' |
| sql_error | 3 | q14: What percent of total revenue comes from the Books category? -> 'The percent of total revenue that comes from the Books category is ' |

## Per question (passed/trials)

q01: 1/3, q02: 0/3, q03: 3/3, q04: 2/3, q05: 0/3, q06: 3/3, q07: 1/3, q08: 0/3, q09: 1/3, q10: 3/3, q11: 3/3, q12: 0/3, q13: 1/3, q14: 0/3, q15: 0/3, q16: 0/3, q17: 0/3, q18: 0/3, q19: 0/3, q20: 0/3, q21: 2/3
