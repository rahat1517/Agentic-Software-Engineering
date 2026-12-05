import json

SEARCH_LIMIT = 10
LIST_MAX = 20


def load_notices(path="notices.jsonl"):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip() != ""]


def make_tools(notices):
    def search_notices(query):
        words = query.lower().split()
        results = []
        for notice in notices:
            text = (notice["title"] + " " + notice["text"]).lower()
            if words and all(word in text for word in words):
                results.append({"id": notice["id"], "title": notice["title"]})
        return {"ok": True, "query": query, "results": results[:SEARCH_LIMIT]}

    def get_notice(notice_id):
        for notice in notices:
            if notice["id"] == notice_id:
                return {"ok": True, "id": notice["id"], "title": notice["title"], "category": notice["category"],
                        "published": notice["published"], "text": notice["text"]}
        return {"ok": False, "error": "notice_not_found", "message": "No notice has the ID " + notice_id + "."}

    def list_notices(limit, category=None):
        limit = max(1, min(limit, LIST_MAX))
        results = []
        for notice in notices:
            if category is None or notice["category"] == category:
                results.append({"id": notice["id"], "title": notice["title"]})
        return {"ok": True, "category": category, "results": results[:limit]}

    return {
        "search_notices": {
            "function": search_notices,
            "args": {"query": "string"},
            "required": ["query"],
            "description": "Find notices whose title or text contains all the words of the query.",
        },
        "get_notice": {
            "function": get_notice,
            "args": {"notice_id": "string"},
            "required": ["notice_id"],
            "description": "Get the full text of one notice by its ID, for example N-042.",
        },
        "list_notices": {
            "function": list_notices,
            "args": {"limit": "integer", "category": "string"},
            "required": ["limit"],
            "description": "List notice IDs and titles, at most 20, optionally only one category.",
        },
    }


def describe_tools(tools):
    lines = []
    for name, spec in tools.items():
        args = []
        for arg, arg_type in spec["args"].items():
            needed = "required" if arg in spec["required"] else "optional"
            args.append(arg + " (" + arg_type + ", " + needed + ")")
        lines.append("- " + name + ": " + spec["description"] + " Args: " + ", ".join(args))
    return "\n".join(lines)
