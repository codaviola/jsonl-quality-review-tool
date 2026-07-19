import unittest

from jsonl_validator.tag_analysis import find_tag_boundary_issues


class TagBoundaryTests(unittest.TestCase):
    def test_reports_newline_tag_between_particle_and_noun_phrase(self) -> None:
        issues = find_tag_boundary_issues(
            "이것은\n<tag_sample_01>\n모양입니다.",
            line=1,
            record_id="sample-tag",
            field="content",
            pos_analyzer=None,
        )

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].rule, "suspicious_tag_boundary")
        self.assertIn("같은 줄", issues[0].message)

    def test_does_not_report_tag_after_completed_sentence(self) -> None:
        issues = find_tag_boundary_issues(
            "설명이 끝났습니다.\n<tag_sample_02>\n다음 설명입니다.",
            line=1,
            record_id="sample-tag-ok",
            field="content",
            pos_analyzer=None,
        )

        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
