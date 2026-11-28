import copy
import unittest

from contract import is_compatible
from validate import load_schema


class TestContract(unittest.TestCase):
    def setUp(self):
        self.v1 = load_schema("schema_v1.json")

    def test_additive_change_is_accepted(self):
        v2 = copy.deepcopy(self.v1)
        v2["schema_version"] = 2
        v2["properties"]["contact"] = {"type": "string"}
        self.assertTrue(is_compatible(self.v1, v2))

    def test_removing_a_field_is_breaking(self):
        v2 = copy.deepcopy(self.v1)
        v2["schema_version"] = 2
        del v2["properties"]["date"]
        v2["required"].remove("date")
        self.assertFalse(is_compatible(self.v1, v2))

    def test_changing_a_type_is_breaking(self):
        v2 = copy.deepcopy(self.v1)
        v2["schema_version"] = 2
        v2["properties"]["date"] = {"type": "integer"}
        self.assertFalse(is_compatible(self.v1, v2))

    def test_new_required_field_is_breaking(self):
        v2 = copy.deepcopy(self.v1)
        v2["schema_version"] = 2
        v2["properties"]["contact"] = {"type": "string"}
        v2["required"].append("contact")
        self.assertFalse(is_compatible(self.v1, v2))

    def test_removing_an_enum_value_is_breaking(self):
        v2 = copy.deepcopy(self.v1)
        v2["schema_version"] = 2
        v2["properties"]["category"]["enum"].remove("fee")
        self.assertFalse(is_compatible(self.v1, v2))


if __name__ == "__main__":
    unittest.main()
