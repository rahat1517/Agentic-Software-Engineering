def is_compatible(old, new):
    if new["schema_version"] < old["schema_version"]:
        return False
    for field, rule in old["properties"].items():
        if field not in new["properties"]:
            return False
        if new["properties"][field]["type"] != rule["type"]:
            return False
        if "enum" in rule:
            new_values = new["properties"][field].get("enum", rule["enum"])
            for value in rule["enum"]:
                if value not in new_values:
                    return False
    for field in new["required"]:
        if field not in old["required"]:
            return False
    return True
