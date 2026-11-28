import json

TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "object": dict, "array": list}


def load_schema(path="schema_v1.json"):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def parse_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            return None
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None


def validate(data, schema):
    errors = []
    if not isinstance(data, dict):
        return ["output is not a JSON object"]
    for field in schema["required"]:
        if field not in data or data[field] is None:
            errors.append("missing required field: " + field)
    for field, rule in schema["properties"].items():
        if field not in data or data[field] is None:
            continue
        if not isinstance(data[field], TYPES[rule["type"]]):
            errors.append(field + " should be " + rule["type"])
        elif "enum" in rule and data[field] not in rule["enum"]:
            errors.append(field + " must be one of " + ", ".join(rule["enum"]))
    return errors


def check_output(text, schema):
    data = parse_json(text)
    if data is None:
        return None, ["output is not valid JSON"]
    return data, validate(data, schema)
