"""Fake backends so every test runs without Ollama."""
from __future__ import annotations

from agentlab.lm import Reply


def reply(content="", prompt=100, completion=10, total=0.5, load=0.0, done="stop"):
    return Reply(content=content, prompt_tokens=prompt, completion_tokens=completion,
                 total_s=total, load_s=load, wall_s=total, done_reason=done)


class ScriptedBackend:
    """Returns the scripted replies in order (an Exception item is raised instead)."""
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def chat(self, model, messages, options=None, fmt=None, keep_alive=None):
        self.calls.append(list(messages))
        item = self.replies.pop(0)
        if isinstance(item, Exception):
            raise item
        return reply(item)

    def unload(self, model):
        pass


class FakeTokenBackend:
    """Token counts: overhead + chars//2 for the user text, x3 for non-ASCII. Simulates Ollama's prompt cache:
    if the same user text is sent twice with no unload in between, prompt_eval_count collapses to 1."""
    OVERHEAD = 20

    def __init__(self, cache_bug=True):
        self.last_user, self.unloads, self.chats, self.cache_bug = None, 0, 0, cache_bug

    def chat(self, model, messages, options=None, fmt=None, keep_alive=None):
        self.chats += 1
        user = messages[-1]["content"]
        factor = 3 if any(ord(c) > 127 for c in user) else 1
        tokens = self.OVERHEAD + max(1, len(user) * factor // 2)
        if self.cache_bug and user == self.last_user:
            tokens = 1
        self.last_user = user
        return reply("x" * 8, prompt=tokens, completion=len(user) // 4 + 1, total=1.0 + factor, load=0.4)

    def unload(self, model):
        self.unloads += 1
        self.last_user = None
