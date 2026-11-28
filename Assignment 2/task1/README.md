# Task 1: KV-cache size of Qwen2.5-7B

```bash
python -m unittest
python kv_cache.py
```

Formula: `bytes per token = 2 (K and V) x layers x kv_heads x head_dim x bytes per number`

Qwen2.5-7B (from its `config.json`): 28 layers, 4 key-value heads (grouped-query attention), head_dim 128
(3584 hidden / 28 attention heads), fp16 = 2 bytes.

| tokens | bytes | MiB | GiB |
|---|---|---|---|
| per token | 57,344 | 0.055 | |
| 8k (8192) | 469,762,048 | 448 | 0.438 |
| 32k (32768) | 1,879,048,192 | 1792 | 1.75 |

Put the answer key numbers (in MiB) into `ANSWER_KEY_MIB` in `kv_cache.py` and run it again to see the difference
and PASS/FAIL (pass = within 10%).
