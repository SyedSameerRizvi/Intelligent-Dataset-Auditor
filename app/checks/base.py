from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FindingOut:
    finding_type: str
    issue_name: str
    severity: str           # low/medium/high/critical
    confidence: float       # 0..1
    description: str
    evidence: dict[str, Any]
