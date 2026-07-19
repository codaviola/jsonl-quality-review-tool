from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .models import ValidationIssue
from .profile_rules import validate_profile
from .tag_analysis import find_tag_boundary_issues


def walk_strings(value: Any, prefix: str = "") -> Iterator[tuple[str, str]]:
    """Yield dotted paths and text values from nested dictionaries and lists."""

    if isinstance(value, str):
        yield prefix, value
    elif isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            yield from walk_strings(child, path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_strings(child, f"{prefix}[{index}]")


class JsonlValidator:
    """Validate JSONL syntax and nested text without modifying the input file."""

    def __init__(
        self,
        *,
        use_kiwi: bool = True,
        record_id_field: str = "record_id",
        profile: dict[str, Any] | None = None,
    ) -> None:
        self.record_id_field = record_id_field
        self.profile = profile
        self._kiwi = self._load_kiwi() if use_kiwi else None

    @staticmethod
    def _load_kiwi() -> Any | None:
        try:
            from kiwipiepy import Kiwi

            return Kiwi()
        except (ImportError, OSError, RuntimeError):
            return None

    def _analyze_pos(self, text: str) -> tuple[str | None, str | None]:
        if self._kiwi is None or not text.strip():
            return None, None
        try:
            tokens = self._kiwi.analyze(text)[0][0]
        except (IndexError, TypeError, ValueError, RuntimeError):
            return None, None
        if not tokens:
            return None, None
        return tokens[-1].tag, tokens[0].tag

    def validate_file(self, path: str | Path) -> list[ValidationIssue]:
        source = Path(path)
        issues: list[ValidationIssue] = []

        with source.open("r", encoding="utf-8") as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                if not raw_line.strip():
                    continue
                issues.extend(self.validate_line(raw_line, line_number))

        return issues

    def validate_line(self, raw_line: str, line_number: int) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        stripped = raw_line.strip()

        raw_record_id = re.search(
            rf'"{re.escape(self.record_id_field)}"\s*:\s*"([^"]+)"',
            raw_line,
        )
        fallback_id = raw_record_id.group(1) if raw_record_id else ""

        if "\ufeff" in raw_line:
            issues.append(
                ValidationIssue(
                    line=line_number,
                    rule="bom_character",
                    message="레코드 내부에 UTF-8 BOM 문자가 있습니다.",
                    record_id=fallback_id,
                )
            )

        if "]]]" in raw_line:
            issues.append(
                ValidationIssue(
                    line=line_number,
                    record_id=fallback_id,
                    rule="triple_closing_bracket",
                    message="닫는 대괄호가 세 번 연속으로 나타납니다. 수작업 확인이 필요합니다.",
                    snippet="]]]",
                )
            )

        try:
            record = json.loads(stripped)
        except json.JSONDecodeError as error:
            return issues + [
                ValidationIssue(
                    line=line_number,
                    record_id=fallback_id,
                    rule="json_parse_error",
                    message=f"JSON 문법을 해석할 수 없습니다: {error.msg}",
                    snippet=stripped[:120],
                )
            ]

        if not isinstance(record, dict):
            return issues + [
                ValidationIssue(
                    line=line_number,
                    rule="record_not_object",
                    message="각 JSONL 레코드는 JSON 객체여야 합니다.",
                    snippet=stripped[:120],
                )
            ]

        record_id = str(record.get(self.record_id_field, ""))
        pos_analyzer = self._analyze_pos if self._kiwi is not None else None

        for field, value in walk_strings(record):
            if value.endswith("\n"):
                issues.append(
                    ValidationIssue(
                        line=line_number,
                        record_id=record_id,
                        field=field,
                        rule="trailing_newline",
                        message="문자열 끝에 개행 문자가 있습니다.",
                        snippet=repr(value[-40:]),
                    )
                )

            if "////" in value:
                issues.append(
                    ValidationIssue(
                        line=line_number,
                        record_id=record_id,
                        field=field,
                        rule="repeated_slash",
                        message="반복 슬래시 '////' 패턴이 있습니다.",
                        snippet=value[:80],
                    )
                )

            if re.search(r'\n"', value):
                issues.append(
                    ValidationIssue(
                        line=line_number,
                        record_id=record_id,
                        field=field,
                        rule="newline_before_quote",
                        message="개행 직후 큰따옴표가 있습니다.",
                        snippet=value[:80],
                    )
                )

            issues.extend(
                find_tag_boundary_issues(
                    value,
                    line=line_number,
                    record_id=record_id,
                    field=field,
                    pos_analyzer=pos_analyzer,
                )
            )

        if self.profile:
            def make_issue(
                rule: str,
                message: str,
                field: str = "",
                snippet: str = "",
            ) -> ValidationIssue:
                return ValidationIssue(
                    line=line_number,
                    record_id=record_id,
                    field=field,
                    rule=rule,
                    message=message,
                    snippet=snippet,
                )

            issues.extend(validate_profile(record, self.profile, add_issue=make_issue))

        return issues
