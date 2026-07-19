import json
import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from jsonl_validator.cli import main


class CliTests(unittest.TestCase):
    def test_writes_json_report(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.jsonl"
            report = root / "report.json"
            source.write_text('{"record_id":"x","text":"오류 ////"}\n', encoding="utf-8")

            exit_code = main([str(source), "--no-kiwi", "--output", str(report)])
            payload = json.loads(report.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 1)
        self.assertEqual(payload["issue_count"], 1)
        self.assertEqual(payload["issues"][0]["rule"], "repeated_slash")

    def test_rejects_non_object_profile_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.jsonl"
            profile = root / "profile.json"
            source.write_text('{"record_id":"x"}\n', encoding="utf-8")
            profile.write_text("[]", encoding="utf-8")
            error_output = io.StringIO()

            with redirect_stderr(error_output):
                exit_code = main(
                    [str(source), "--no-kiwi", "--profile", str(profile)]
                )

        self.assertEqual(exit_code, 2)
        self.assertIn("프로필 로드 오류", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()
