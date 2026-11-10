# Assignment 2 measured results

Model `qwen2.5:3b`, options {'temperature': 0, 'seed': 42, 'num_predict': 256, 'num_ctx': 4096}, fixed system prompt, template+system baseline = **25 input tokens**, fresh state per call = True.

## Totals (50 pairs)

| measure | English | Bangla | Bangla / English |
|---|---|---|---|
| input_tokens | 2008 | 4686 | 2.334 |
| net_input_tokens | 758 | 3436 | 4.533 |
| output_tokens | 2097 | 6617 | 3.155 |
| cost_usd | 0.0016 | 0.0047 | 2.997 |
| mean_latency_s | 11.4546 | 19.9213 | 1.739 |
| truncated_answers | 1 | 15 | 15.000 |

## Per-pair ratio spread (Bangla / English)

| ratio | mean | median | min | max | 95% bootstrap CI of mean |
|---|---|---|---|---|---|
| input_ratio | 2.168 | 2.000 | 1.118 | 4.153 | [1.981, 2.373] |
| net_input_ratio | 4.569 | 4.563 | 1.444 | 10.000 | [4.132, 5.047] |
| output_ratio | 5.439 | 4.376 | 0.884 | 19.667 | [4.346, 6.694] |
| cost_ratio | 3.817 | 3.622 | 1.168 | 9.026 | [3.307, 4.358] |

## By category (largest cost gap first)

| category | pairs | mean input ratio | mean output ratio | mean cost ratio |
|---|---|---|---|---|
| question | 10 | 1.62 | 5.96 | 4.47 |
| instruction | 10 | 2.08 | 6.34 | 4.20 |
| explanation | 8 | 1.98 | 4.55 | 4.14 |
| summarise | 7 | 2.85 | 4.60 | 3.88 |
| arithmetic | 8 | 1.52 | 8.23 | 3.56 |
| long | 7 | 3.35 | 2.08 | 2.20 |

## Candidates for the 'surprising ratio' case

- pair 6 (question): input x1.76, output x14.64, cost x9.03. EN: 'What is the largest planet in the solar system?'
- pair 12 (instruction): input x2.50, output x10.11, cost x7.95. EN: 'List three healthy breakfast foods.'
- pair 9 (question): input x1.66, output x9.85, cost x7.92. EN: 'How many continents are there on Earth?'
- pair 44 (long): input x3.52, output x1.00, cost x1.17. EN: "I am planning a trip to Cox's Bazar with my family next month. We will"
- pair 48 (long): input x3.25, output x1.21, cost x1.36. EN: 'I want to learn programming but I have never written any code. I can s'
- pair 50 (long): input x3.08, output x0.88, cost x1.38. EN: 'Explain the difference between a virus and a bacterium. Mention one di'
