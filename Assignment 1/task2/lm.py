import json
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:3b"


def send_chat(body):
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read().decode("utf-8"))


def chat(messages, model=MODEL, json_mode=False, options=None):
    body = {"model": model, "messages": messages, "stream": False}
    if json_mode:
        body["format"] = "json"
    if options:
        body["options"] = options
    result = send_chat(body)
    return {
        "text": result["message"]["content"],
        "input_tokens": result.get("prompt_eval_count", 0),
        "output_tokens": result.get("eval_count", 0),
    }
