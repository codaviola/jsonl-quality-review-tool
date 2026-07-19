import re
from collections.abc import Callable

from .models import ValidationIssue

TAG_PATTERN = re.compile(r"\n<tag_[^>]+>\n", re.UNICODE)

NORMAL_ENDING = re.compile(
    r"(?:이다|한다|된다|있다|없다|같다|크다|작다|높다|낮다|[。.?!]|[0-9])\s*$"
)
NORMAL_BULLET = re.compile(r"(?:^|\n)[\-•→·]\s*[^,\n]*$")
NORMAL_LABEL = re.compile(r"^[가나다라마]\s*$")

ERROR_POS_BEFORE = {"JX", "JC", "JKO", "JKS", "JKB", "JKG", "EC", "ETM", "MAJ"}
ERROR_POS_AFTER = {"MAJ", "JC", "JX", "JKO", "EC"}


def _last_pos(text: str, analyze: Callable[[str], tuple[str | None, str | None]]) -> str | None:
    return analyze(text)[0] if text.strip() else None


def _first_pos(text: str, analyze: Callable[[str], tuple[str | None, str | None]]) -> str | None:
    return analyze(text)[1] if text.strip() else None


def find_tag_boundary_issues(
    value: str,
    *,
    line: int,
    record_id: str,
    field: str,
    pos_analyzer: Callable[[str], tuple[str | None, str | None]] | None = None,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    for match in TAG_PATTERN.finditer(value):
        before = value[max(0, match.start() - 50) : match.start()].strip()
        after = value[match.end() : min(len(value), match.end() + 50)].strip()

        before_line = before.split("\n")[-1].strip()
        after_line = after.split("\n")[0].strip()

        if NORMAL_BULLET.search(before):
            continue
        if NORMAL_LABEL.fullmatch(before_line) or NORMAL_LABEL.fullmatch(after_line):
            continue
        if NORMAL_ENDING.search(before):
            continue

        reason = ""
        if pos_analyzer is not None:
            before_pos = _last_pos(before, pos_analyzer)
            after_pos = _first_pos(after, pos_analyzer)
            if before_pos in ERROR_POS_BEFORE:
                reason = (
                    "개행된 태그가 문장 성분 사이를 끊습니다. "
                    f"한 줄 배치 여부를 수작업으로 확인하세요 ({before_pos})."
                )
            elif after_pos in ERROR_POS_AFTER:
                reason = (
                    "개행된 태그 뒤가 조사·어미로 이어집니다. "
                    f"한 줄 배치 여부를 수작업으로 확인하세요 ({after_pos})."
                )
        else:
            particle = re.compile(r"[가-힣](?:과|와|을|를|이|가|은|는|의|에|고|며|서|면)\s*$")
            connective = re.compile(r"^(?:따라서|이므로|이어서|이고|이며|그러므로|그래서)")
            if particle.search(before):
                reason = (
                    "개행된 태그 앞이 조사 또는 연결 어미로 끝납니다. "
                    "태그를 문장과 같은 줄에 둘지 수작업으로 확인하세요."
                )
            elif connective.match(after):
                reason = (
                    "개행된 태그 뒤가 연결 표현으로 시작합니다. "
                    "태그를 문장과 같은 줄에 둘지 수작업으로 확인하세요."
                )

        if reason:
            start = max(0, match.start() - 25)
            end = min(len(value), match.end() + 25)
            issues.append(
                ValidationIssue(
                    line=line,
                    record_id=record_id,
                    field=field,
                    rule="suspicious_tag_boundary",
                    message=reason,
                    snippet=value[start:end],
                )
            )

    return issues
