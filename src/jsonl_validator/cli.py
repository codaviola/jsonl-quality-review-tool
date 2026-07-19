from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .models import ValidationIssue
from .validator import JsonlValidator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="중첩 JSONL의 구문 및 텍스트 품질을 검사합니다."
    )
    parser.add_argument("input", type=Path, help="검사할 JSONL 파일")
    parser.add_argument("--output", type=Path, help="JSON 리포트 저장 경로")
    parser.add_argument("--no-kiwi", action="store_true", help="Kiwi 형태소 분석 비활성화")
    parser.add_argument(
        "--id-field",
        default=None,
        help="레코드 식별자로 사용할 최상위 필드명",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        help="공개 가능한 사용자 정의 검수 프로필 JSON",
    )
    return parser


def print_report(path: Path, issues: list[ValidationIssue]) -> None:
    print(f"검사 파일: {path.name}")
    print(f"발견 항목: {len(issues)}개")
    if not issues:
        print("이상 없음")
        return

    for issue in issues:
        identity = f" ({issue.record_id})" if issue.record_id else ""
        field = f" {issue.field}:" if issue.field else ""
        print(f"L{issue.line}{identity} [{issue.rule}]{field} {issue.message}")
        if issue.snippet:
            print(f"  -> {issue.snippet}")


def write_json_report(path: Path, issues: list[ValidationIssue]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "issue_count": len(issues),
        "issues": [issue.to_dict() for issue in issues],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        profile = load_profile(args.profile) if args.profile else None
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        print(f"프로필 로드 오류: {error}", file=sys.stderr)
        return 2

    profile_id_field = profile.get("record_id_field") if profile else None
    record_id_field = args.id_field or profile_id_field or "record_id"
    validator = JsonlValidator(
        use_kiwi=not args.no_kiwi,
        record_id_field=record_id_field,
        profile=profile,
    )

    try:
        issues = validator.validate_file(args.input)
    except (OSError, UnicodeError) as error:
        print(f"실행 오류: {error}", file=sys.stderr)
        return 2

    print_report(args.input, issues)
    if args.output:
        write_json_report(args.output, issues)
        print(f"리포트 저장: {args.output}")

    return 1 if issues else 0


def load_profile(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("프로필은 JSON 객체여야 합니다.")
    return payload


if __name__ == "__main__":
    raise SystemExit(main())
