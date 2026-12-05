import json
import time
import uuid

from lm import cost_usd
from tools import describe_tools

MAX_STEPS = 6

SYSTEM_PROMPT = """You answer questions about university notices. Use the tools to read the notices.

Tools:
{tools}

Each turn, reply with exactly one JSON object, either
{{"tool": "<tool name>", "args": {{...}}}}
or, when you know the answer,
{{"final": "<your answer>"}}

Rules for the final answer:
- Write dates as YYYY-MM-DD.
- Write notice IDs like N-001.
- A deadline is the last date to do something, not the date the notice was published.
- If the notice gives no deadline, answer "No deadline is given."
"""

TYPES = {"string": str, "integer": int}


def check_args(args, spec):
    for name in spec["required"]:
        if name not in args:
            return "missing required argument: " + name
    for name, value in args.items():
        if name not in spec["args"]:
            return "unknown argument: " + name
        if isinstance(value, bool) or not isinstance(value, TYPES[spec["args"][name]]):
            return "argument " + name + " must be " + spec["args"][name]
    return None


def parse_reply(text, tools):
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, "reply is not valid JSON"
    if not isinstance(data, dict):
        return None, "reply is not a JSON object"
    if "final" in data:
        if not isinstance(data["final"], str) or data["final"].strip() == "":
            return None, "final answer must be a non-empty string"
        return {"type": "final", "answer": data["final"]}, None
    if "tool" in data:
        name = data["tool"]
        if name not in tools:
            return None, "unknown tool: " + str(name)
        args = data.get("args", {})
        if not isinstance(args, dict):
            return None, "args must be a JSON object"
        problem = check_args(args, tools[name])
        if problem:
            return None, problem
        return {"type": "tool", "tool": name, "args": args}, None
    return None, "reply has neither 'tool' nor 'final'"


def run_tool(tools, name, args):
    try:
        return tools[name]["function"](**args)
    except TimeoutError as error:
        return {"ok": False, "error": "timeout", "message": "The tool timed out: " + str(error)}
    except Exception as error:
        return {"ok": False, "error": "tool_error", "message": type(error).__name__ + ": " + str(error)}


def run_agent(prompt, model, tools, max_steps=MAX_STEPS, task_id="", run_id=None):
    if run_id is None:
        run_id = uuid.uuid4().hex
    start = time.perf_counter()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(tools=describe_tools(tools))},
        {"role": "user", "content": prompt},
    ]
    trace = []
    steps = 0
    tool_calls = 0
    input_tokens = 0
    output_tokens = 0
    status = "step_limit"
    final_answer = None

    while steps < max_steps:
        steps += 1
        reply = model(messages)
        if input_tokens is not None and reply.get("input_tokens") is not None:
            input_tokens += reply["input_tokens"]
        else:
            input_tokens = None
        if output_tokens is not None and reply.get("output_tokens") is not None:
            output_tokens += reply["output_tokens"]
        else:
            output_tokens = None
        messages.append({"role": "assistant", "content": reply["text"]})

        action, error = parse_reply(reply["text"], tools)
        if error:
            status = "malformed_reply"
            trace.append({"step": steps, "model_reply": reply["text"], "error": error})
            break
        if action["type"] == "final":
            status = "completed"
            final_answer = action["answer"]
            trace.append({"step": steps, "model_reply": reply["text"], "final_answer": final_answer})
            break

        tool_calls += 1
        call_id = "call_" + str(tool_calls)
        observation = run_tool(tools, action["tool"], action["args"])
        trace.append({"step": steps, "model_reply": reply["text"], "call_id": call_id,
                      "tool": action["tool"], "args": action["args"], "observation": observation})
        messages.append({"role": "user", "content": "OBSERVATION " + call_id + ": " + json.dumps(observation)})

    return {
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "final_answer": final_answer,
        "steps": steps,
        "tool_calls": tool_calls,
        "tokens": {"input": input_tokens, "output": output_tokens},
        "cost_usd": cost_usd(input_tokens, output_tokens),
        "wall_clock_ms": round((time.perf_counter() - start) * 1000, 1),
        "trace": trace,
    }
