import json
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:3b"
OPTIONS = {"temperature": 0.7, "num_ctx": 8192, "num_predict": 300}
INPUT_PRICE_PER_MILLION = 0.15
OUTPUT_PRICE_PER_MILLION = 0.60


def cost_usd(input_tokens, output_tokens):
    if input_tokens is None or output_tokens is None:
        return None
    return (input_tokens * INPUT_PRICE_PER_MILLION + output_tokens * OUTPUT_PRICE_PER_MILLION) / 1000000


def ollama_model(messages):
    body = {"model": MODEL, "messages": messages, "stream": False, "format": "json", "options": OPTIONS}
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.loads(response.read().decode("utf-8"))
    return {
        "text": result["message"]["content"],
        "input_tokens": result.get("prompt_eval_count"),
        "output_tokens": result.get("eval_count"),
    }
