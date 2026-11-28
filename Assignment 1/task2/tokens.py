import time

import lm

INPUT_PRICE_PER_MILLION = 0.15
OUTPUT_PRICE_PER_MILLION = 0.60

SYSTEM_PROMPT = "You are a helpful assistant. Answer clearly and briefly."
OPTIONS = {"temperature": 0, "seed": 42, "num_predict": 256, "num_ctx": 4096}


def count_tokens(response):
    input_tokens = response.get("prompt_eval_count", 0)
    output_tokens = response.get("eval_count", 0)
    return input_tokens, output_tokens


def cost_usd(input_tokens, output_tokens):
    input_cost = input_tokens * INPUT_PRICE_PER_MILLION / 1000000
    output_cost = output_tokens * OUTPUT_PRICE_PER_MILLION / 1000000
    return input_cost + output_cost


def make_body(prompt, model=lm.MODEL):
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": OPTIONS,
        "keep_alive": 0,
    }


def measure(prompt, send=lm.send_chat, model=lm.MODEL):
    start = time.time()
    response = send(make_body(prompt, model))
    wall_time = time.time() - start

    input_tokens, output_tokens = count_tokens(response)
    if "total_duration" in response:
        latency = (response["total_duration"] - response.get("load_duration", 0)) / 1000000000
    else:
        latency = wall_time

    return {
        "output": response["message"]["content"],
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": cost_usd(input_tokens, output_tokens),
        "latency_s": round(latency, 3),
        "truncated": response.get("done_reason") == "length",
    }
