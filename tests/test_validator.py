import json
import tempfile
import unittest
from pathlib import Path

from jsonl_validator import JsonlValidator


class JsonlValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = JsonlValidator(use_kiwi=False)

    def test_valid_nested_record_has_no_issues(self) -> None:
        raw = json.dumps(
            {"record_id": "ok-1", "nested": {"items": ["정상 문자열", "다른 문자열"]}},
            ensure_ascii=False,
        )
        self.assertEqual(self.validator.validate_line(raw, 1), [])

    def test_reports_parse_error(self) -> None:
        issues = self.validator.validate_line('{"record_id":"bad-1"', 3)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].rule, "json_parse_error")
        self.assertEqual(issues[0].line, 3)

    def test_reports_bom_in_record(self) -> None:
        issues = self.validator.validate_line('\ufeff{"record_id":"bom-1"}', 4)
        rules = {issue.rule for issue in issues}
        self.assertIn("bom_character", rules)

    def test_reports_nested_text_patterns(self) -> None:
        raw = json.dumps(
            {"record_id": "bad-2", "nested": {"text": "오류 //// 문자열\n"}},
            ensure_ascii=False,
        )
        rules = {issue.rule for issue in self.validator.validate_line(raw, 2)}
        self.assertEqual(rules, {"repeated_slash", "trailing_newline"})

    def test_validates_file_line_by_line(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.jsonl"
            path.write_text(
                '{"record_id":"ok","text":"정상"}\n{"record_id":"bad","text":"오류 ////"}\n',
                encoding="utf-8",
            )
            issues = self.validator.validate_file(path)

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].record_id, "bad")


if __name__ == "__main__":
    unittest.main()
