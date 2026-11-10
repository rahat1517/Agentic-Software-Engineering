"""Minimal Ollama client (standard library only) that reports Ollama's own token counts.

If you already have the Class 1 wrapper, you can keep it: the rest of the project only needs
an object with  chat(model, messages, options=None, fmt=None, keep_alive=None) -> Reply
and  unload(model).
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:3b"


class BackendError(RuntimeError):
    """The model server could not be reached or returned an error."""


@dataclass
class Reply:
    content: str
    prompt_tokens: Optional[int]       # Ollama prompt_eval_count (None if Ollama omitted it)
    completion_tokens: Optional[int]   # Ollama eval_count
    total_s: float                     # Ollama total_duration, seconds
    load_s: float                      # Ollama load_duration, seconds (model load time)
    wall_s: float                      # our own wall-clock time, seconds
    done_reason: Optional[str]         # "stop" or "length" (length = cut by num_predict)


class OllamaBackend:
    def __init__(self, host: str = DEFAULT_HOST, timeout: float = 600.0):
        self.host = host.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.host + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            raise BackendError(f"Ollama request to {path} failed: {exc}") from exc

    def chat(self, model, messages, options=None, fmt=None, keep_alive=None) -> Reply:
        payload = {"model": model, "messages": messages, "stream": False, "options": options or {}}
        if fmt:
            payload["format"] = fmt
        if keep_alive is not None:
            payload["keep_alive"] = keep_alive
        t0 = time.perf_counter()
        data = self._post("/api/chat", payload)
        wall = time.perf_counter() - t0
        return Reply(
            content=(data.get("message") or {}).get("content", ""),
            prompt_tokens=data.get("prompt_eval_count"),
            completion_tokens=data.get("eval_count"),
            total_s=data.get("total_duration", 0) / 1e9,
            load_s=data.get("load_duration", 0) / 1e9,
            wall_s=wall,
            done_reason=data.get("done_reason"),
        )

    def unload(self, model: str) -> None:
        """Evict the model from memory so the next call starts with an empty prompt cache."""
        self._post("/api/generate", {"model": model, "keep_alive": 0})
