from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """A single issue found in one JSONL record."""

    line: int
    rule: str
    message: str
    record_id: str = ""
    field: str = ""
    snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
