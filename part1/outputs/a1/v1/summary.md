# Assignment 1 results: variant v1, model qwen2.5:3b

- Questions: 21, trials each: 3, total runs: 63
- **pass@1 = 0.556**, **pass^3 = 0.476**
- Mean tokens per run: 1782.7, mean time per run: 54.05 s
- Final statuses: {'ok': 54, 'step_cap': 9}
- Multi-step questions with 2+ tool calls: 0.667

## By question kind

| kind | questions | pass@1 | pass^3 |
|---|---|---|---|
| simple | 4 | 1.0 | 1.0 |
| join | 4 | 0.75 | 0.75 |
| grouping | 3 | 0.667 | 0.667 |
| calculation | 4 | 0.333 | 0.0 |
| multi | 3 | 0.333 | 0.333 |
| unanswerable | 3 | 0.111 | 0.0 |

## Failure types (most common first)

| type | count | example |
|---|---|---|
| wrong_sql_logic | 11 | q08: What is the name of the customer who placed the most orders? -> 'The customer with id 16 placed the most orders.' |
| loop_limit | 9 | q13: What is the average order value, and what percent above the minimum order value is it? -> '' |
| fabricated_answer | 6 | q19: What is the total profit across all orders? -> 'The total profit across all orders is 218342.016.' |
| sql_error | 2 | q14: What percent of total revenue comes from the Books category? -> 'The total revenue from the Books category is 2731.0306, which is approximately 4' |

## Per question (passed/trials)

q01: 3/3, q02: 3/3, q03: 3/3, q04: 3/3, q05: 3/3, q06: 3/3, q07: 3/3, q08: 0/3, q09: 3/3, q10: 3/3, q11: 0/3, q12: 0/3, q13: 2/3, q14: 1/3, q15: 1/3, q16: 0/3, q17: 3/3, q18: 0/3, q19: 0/3, q20: 0/3, q21: 1/3
