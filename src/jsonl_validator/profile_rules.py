from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .models import ValidationIssue

IssueFactory = Callable[[str, str, str, str], ValidationIssue]


def validate_profile(
    record: dict[str, Any],
    profile: dict[str, Any],
    *,
    add_issue: IssueFactory,
) -> list[ValidationIssue]:
    """Apply user-supplied, schema-agnostic review rules.

    The profile contains only paths and generic constraints. This keeps private
    production schemas outside the public source code.
    """

    issues: list[ValidationIssue] = []

    def report(rule: str, message: str, field: str, snippet: str = "") -> None:
        issues.append(add_issue(rule, message, field, snippet))

    for path in profile.get("non_empty_list_paths", []):
        value = get_path(record, path)
        if isinstance(value, list) and not value:
            report(
                "empty_required_list",
                "목록이 비어 있습니다. 원본과 대조해 수작업 확인이 필요합니다.",
                path,
            )

    for rule in profile.get("empty_map_values_when", []):
        if not condition_matches(record, rule.get("when", {})):
            continue
        path = str(rule.get("path", ""))
        mapping = get_path(record, path)
        if not isinstance(mapping, dict):
            report("expected_mapping", "검사 대상이 객체가 아닙니다.", path)
            continue
        non_empty = [str(key) for key, value in mapping.items() if value != ""]
        if non_empty:
            report(
                "map_value_must_be_empty",
                "이 모드에서는 객체의 모든 value가 빈 문자열이어야 합니다.",
                path,
                ", ".join(non_empty),
            )

    for path in profile.get("key_value_must_differ_paths", []):
        mapping = get_path(record, path)
        if not isinstance(mapping, dict):
            continue
        duplicated = [str(key) for key, value in mapping.items() if key == value]
        if duplicated:
            report(
                "map_key_equals_value",
                "객체의 key와 value가 같습니다. 수작업 확인이 필요합니다.",
                path,
                ", ".join(duplicated),
            )

    for rule in profile.get("collection_value_mappings", []):
        collection_path = str(rule.get("collection_path", ""))
        collection = get_path(record, collection_path)
        if not isinstance(collection, dict):
            continue
        type_field = str(rule.get("type_field", "type"))
        value_field = str(rule.get("value_field", "value"))
        expected = rule.get("expected", {})
        if not isinstance(expected, dict):
            continue
        for item_key, item in collection.items():
            if not isinstance(item, dict):
                continue
            item_type = item.get(type_field)
            if item_type in expected and item.get(value_field) != expected[item_type]:
                report(
                    "collection_value_mismatch",
                    f"{type_field}={item_type!r}에 허용된 {value_field} 값과 다릅니다.",
                    f"{collection_path}.{item_key}.{value_field}",
                    repr(item.get(value_field)),
                )

    return issues


def get_path(record: Any, path: str) -> Any:
    current = record
    if not path:
        return current
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def condition_matches(record: dict[str, Any], condition: dict[str, Any]) -> bool:
    path = str(condition.get("path", ""))
    return get_path(record, path) == condition.get("equals")
