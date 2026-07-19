import json
import unittest

from jsonl_validator import JsonlValidator


SYNTHETIC_PROFILE = {
    "record_id_field": "record_id",
    "non_empty_list_paths": ["review.page_refs"],
    "empty_map_values_when": [
        {
            "path": "review.options",
            "when": {"path": "review.mode", "equals": "visual_choice"},
        }
    ],
    "key_value_must_differ_paths": ["review.labels"],
    "collection_value_mappings": [
        {
            "collection_path": "assets",
            "type_field": "kind",
            "value_field": "format",
            "expected": {"picture": "raster", "grid": "markup"},
        }
    ],
}


class GenericProfileRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = JsonlValidator(use_kiwi=False, profile=SYNTHETIC_PROFILE)

    def rules_for(self, record: dict) -> set[str]:
        issues = self.validator.validate_line(json.dumps(record, ensure_ascii=False), 1)
        return {issue.rule for issue in issues}

    def test_reports_profile_review_candidates(self) -> None:
        record = {
            "record_id": "synthetic-1",
            "text": "가상 문장",
            "review": {
                "mode": "visual_choice",
                "options": {"A": "A", "B": ""},
                "labels": {"x": "x"},
                "page_refs": [],
            },
            "assets": {"asset_1": {"kind": "picture", "format": "markup"}},
        }
        rules = self.rules_for(record)
        self.assertIn("empty_required_list", rules)
        self.assertIn("map_value_must_be_empty", rules)
        self.assertIn("map_key_equals_value", rules)
        self.assertIn("collection_value_mismatch", rules)

    def test_accepts_valid_synthetic_record(self) -> None:
        record = {
            "record_id": "synthetic-2",
            "text": "가상 문장",
            "review": {
                "mode": "visual_choice",
                "options": {"A": "", "B": ""},
                "labels": {"x": "설명"},
                "page_refs": [1],
            },
            "assets": {"asset_1": {"kind": "picture", "format": "raster"}},
        }
        self.assertEqual(self.rules_for(record), set())


if __name__ == "__main__":
    unittest.main()
