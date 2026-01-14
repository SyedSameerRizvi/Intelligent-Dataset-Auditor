from app.checks.base import FindingOut

SEVERITY_WEIGHT = {"low": 5, "medium": 15, "high": 30, "critical": 45}


def compute_overall_risk_score(findings: list[FindingOut]) -> float:
    """
    Deterministic rubric:
    - base score is sum(severity_weight * confidence), capped to 100
    - encourages fewer, high-confidence critical issues to dominate
    """
    raw = 0.0
    for f in findings:
        raw += SEVERITY_WEIGHT.get(f.severity, 10) * float(max(0.0, min(1.0, f.confidence)))
    return float(min(100.0, raw))
