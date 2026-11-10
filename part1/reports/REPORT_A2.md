# Assignment 2 report: English vs Bangla token cost

Model: `qwen2.5:3b` via Ollama <edit if different> · notional prices $0.15 / M input, $0.60 / M output · date <date>

## Method

* 50 aligned pairs (`a2_token_cost/dataset.tsv`), 6 categories, from 4 to about 60 words. Bangla was drafted by an AI
  assistant and **I reviewed every pair** <confirm this is true, and list any pair you changed>.
* Same settings for both languages: fixed system prompt, temperature 0, seed 42, `num_predict` 256, `num_ctx` 4096, no
  language instruction. Pairs are run English then Bangla.
* Counts are Ollama's `prompt_eval_count` and `eval_count`. Template overhead: the fixed system prompt plus chat template
  cost **<baseline_tokens> tokens** (measured once with the prompt "."; `baseline.json`). I report gross and net input.
* Caching: model unloaded before every call, so each call has an empty prompt cache; counts below the baseline would be
  retried. Retries used: <sum of cache_retries column>. Latency excludes model load time.
* Output cut off by `num_predict`: English <n>, Bangla <n> answers (`truncated` column). <say how this affects output ratios>

## Measures (paste from `outputs/a2/summary.md`)

| measure | English | Bangla | Bangla / English |
|---|---|---|---|
| total input tokens | | | |
| total output tokens | | | |
| total cost (notional $) | | | |
| mean latency (s) | | | |

| per-pair ratio | mean | median | min | max | 95% CI of mean |
|---|---|---|---|---|---|
| input (gross) | | | | | |
| input (net of template) | | | | | |
| output | | | | | |
| total cost | | | | | |

Chart: `outputs/a2/ratio_chart.svg` (cost ratio per pair, coloured by category). <embed or attach>

## Findings

* Largest gaps by category: <from the category table>.
* One surprising prompt: pair <id>, <ratio>. <Your explanation: tokenisation of the words, digits, quotes, English loan
  words such as "ইমেইল", answer length difference, truncation ...>
* Quality check of 10 pairs (`quality_check.csv`): Bangla answer as correct and useful in <x>/10. <describe the failures>
* Conclusion: <what a Bangla user pays relative to English for this model, with the interval, not just the mean>.

## Limits

* One model and one tokenizer; ratios do not transfer to other models. Prices are notional.
* Single run per prompt at temperature 0 (deterministic, so no run-to-run spread; the spread reported is across pairs).
* Bangla answers can be longer or shorter for reasons unrelated to tokenisation; that is why output tokens are reported separately.
