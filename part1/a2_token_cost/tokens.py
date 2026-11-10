"""Token counting and cost, using the counts Ollama itself reports (prompt_eval_count / eval_count).

Template overhead: every chat call carries the model's chat template plus our fixed system prompt. We use the SAME
fixed system prompt for every call and measure the overhead once (`baseline()`: a one-character user prompt "."),
so reports can show gross input tokens (what is billed) and net input tokens (gross minus baseline = the user text).

Prompt caching: Ollama can reuse the cached prefix of a previous prompt and then reports a SMALLER prompt_eval_count.
Default behaviour: unload the model before every call, so each call starts from an empty cache ("fresh state").
Safety net: if a count comes back missing or below the baseline (impossible for a real prompt), we treat it as a
cache hit, unload and retry; if it still fails we raise instead of recording a wrong number.
Latency excludes model-load time (Ollama's load_duration) so unloading does not distort it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

PRICE_IN_PER_M = 0.15    # notional dollars per million input tokens
PRICE_OUT_PER_M = 0.60   # notional dollars per million output tokens
SYSTEM_PROMPT = "You are a helpful assistant. Answer briefly and clearly."
BASELINE_PROMPT = "."
DEFAULT_OPTIONS = {"temperature": 0, "seed": 42, "num_predict": 256, "num_ctx": 4096}
MAX_CACHE_RETRIES = 2


class CacheSuspected(RuntimeError):
    pass


def cost_usd(input_tokens: int, output_tokens: int) -> float:
    return (input_tokens * PRICE_IN_PER_M + output_tokens * PRICE_OUT_PER_M) / 1_000_000


@dataclass
class Measurement:
    output: str
    input_tokens: int
    output_tokens: int
    latency_s: float          # generation time, model-load time excluded
    done_reason: Optional[str]
    truncated: bool           # True if num_predict cut the answer short
    cache_retries: int


class TokenMeter:
    def __init__(self, backend, model: str, system_prompt: str = SYSTEM_PROMPT, options: Optional[dict] = None,
                 fresh: bool = True):
        self.backend, self.model, self.system_prompt = backend, model, system_prompt
        self.options = dict(DEFAULT_OPTIONS, **(options or {}))
        self.fresh = fresh
        self._baseline: Optional[int] = None

    def _call(self, prompt: str, unload: bool):
        if unload:
            self.backend.unload(self.model)
        messages = [{"role": "system", "content": self.system_prompt}, {"role": "user", "content": prompt}]
        return self.backend.chat(self.model, messages, options=self.options)

    def baseline(self) -> int:
        """Input tokens of the chat template + system prompt + a one-character user prompt. Measured once, fresh."""
        if self._baseline is None:
            reply = self._call(BASELINE_PROMPT, unload=True)
            if reply.prompt_tokens is None:
                raise CacheSuspected("Ollama did not report prompt_eval_count for the baseline prompt")
            self._baseline = reply.prompt_tokens
        return self._baseline

    @staticmethod
    def _suspect(reply, baseline: int) -> bool:
        return reply.prompt_tokens is None or reply.prompt_tokens < baseline

    def measure(self, prompt: str) -> Measurement:
        base = self.baseline()
        retries = 0
        reply = self._call(prompt, unload=self.fresh)
        while self._suspect(reply, base):
            if retries >= MAX_CACHE_RETRIES:
                raise CacheSuspected(f"input token count {reply.prompt_tokens} is below the baseline {base} "
                                     f"even after {retries} fresh retries; refusing to record it")
            retries += 1
            reply = self._call(prompt, unload=True)
        latency = reply.total_s - reply.load_s if reply.total_s else reply.wall_s - reply.load_s
        return Measurement(output=reply.content, input_tokens=reply.prompt_tokens,
                           output_tokens=reply.completion_tokens or 0, latency_s=max(latency, 0.0),
                           done_reason=reply.done_reason, truncated=(reply.done_reason == "length"),
                           cache_retries=retries)
