import json
import logging
from typing import Any

from app.core.config import settings
from app.llm.prompts import SYSTEM_PROMPT, REPORT_SCHEMA
from app.llm.groq_client import GroqLLMClient

log = logging.getLogger(__name__)



def generate_grounded_report(findings: list[dict], overall_risk_score: float) -> tuple[dict, dict]:
    """
    If LLM is enabled and provider=groq, call Groq to produce a structured report.
    If anything fails, fall back to deterministic, grounded report.
    """
    if settings.llm_enabled and settings.llm_provider.lower() == "groq":
        try:
            report = _generate_with_groq(findings, overall_risk_score)
            report = _coerce_report_types(report)
            _validate_report_schema(report)
            meta = {
                "llm_enabled": True,
                "provider": "groq",
                "model": settings.llm_model,
                "mode": "llm",
            }
            return report, meta
        except Exception as e:
            log.error("Groq LLM failed. Falling back to deterministic report.")
            log.error("Exception type: %s", type(e).__name__)
            log.error("Exception message: %s", str(e))
            log.exception("Full stack trace:")


    # fallback
    report = _generate_with_groq(findings, overall_risk_score)
    report = _coerce_report_types(report)
    _validate_report_schema(report)
    meta = {
        "llm_enabled": settings.llm_enabled,
        "provider": settings.llm_provider,
        "model": settings.llm_model or "disabled",
        "mode": "deterministic_fallback",
    }
    return report, meta


def _generate_with_groq(findings: list[dict], overall_risk_score: float) -> dict[str, Any]:
    """
    We pass ONLY computed findings and score. The model must ground every statement in them.
    """
    user_payload = {
        "overall_risk_score": overall_risk_score,
        "findings": findings,
        "output_schema": {
            "executive_summary": "string",
            "key_risks": ["string"],
            "recommended_actions": ["string"],
            "assumptions_and_limits": ["string"],
            "confidence_notes": ["string"],
            "questions_for_data_owner": ["string"],
        },
        "rules": [
            "Use ONLY the provided findings and overall_risk_score.",
            "Return ONLY JSON (no markdown, no commentary).",
            "All array fields MUST be arrays of strings (no objects).",
            "assumptions_and_limits MUST be a JSON array of strings, even if it contains only one item.",
            "confidence_notes MUST be a JSON array of strings.",
            "questions_for_data_owner MUST be a JSON array of strings.",
            "recommended_actions MUST be a JSON array of strings and each action must reference the issue_name it addresses.",
            "Do not invent statistics, counts, columns, or tests not present in findings.",
            "Return ONLY these keys: executive_summary, key_risks, recommended_actions, assumptions_and_limits, confidence_notes, questions_for_data_owner."
        ],
    }

    user_prompt = (
        "Generate an audit report as JSON.\n"
        "You are given structured findings from deterministic checks.\n"
        "Your job is to translate them into plain language and remediation steps.\n\n"
        f"INPUT:\n{json.dumps(user_payload, ensure_ascii=False)}\n"
    )

    client = GroqLLMClient()
    report = client.generate_json(system_prompt=SYSTEM_PROMPT, user_prompt=user_prompt)

    return report


def _deterministic_fallback(findings: list[dict], overall_risk_score: float) -> dict:
    key_risks = []
    actions = []
    for f in sorted(findings, key=lambda x: (x.get("severity", ""), x.get("confidence", 0)), reverse=True)[:8]:
        key_risks.append(f'{f.get("issue_name")} (severity={f.get("severity")}, confidence={f.get("confidence")})')
        actions.append(_action_for_issue(f.get("issue_name", "")))

    return {
        "executive_summary": f"Overall dataset risk score is {overall_risk_score:.1f}/100 based on deterministic quality checks.",
        "key_risks": key_risks,
        "recommended_actions": [a for a in actions if a],
        "assumptions_and_limits": [
            "Audit is based on the provided dataset snapshot only.",
            "Detectors are deterministic; narrative may fall back if LLM is unavailable.",
        ],
        "confidence_notes": [
            "Confidence reflects heuristic thresholds and statistical signals, not model predictive accuracy."
        ],
        "questions_for_data_owner": [
            "What is the intended prediction target and evaluation split strategy?",
            "Are any columns derived from post-outcome information (potential leakage)?",
            "Are there known upstream schema changes or late-arriving fields?",
        ],
    }


def _action_for_issue(issue_name: str) -> str:
    mapping = {
        "High missingness in columns": "Review missingness causes; apply imputation or drop high-missing features; add missingness indicators if appropriate.",
        "Duplicate rows detected": "Deduplicate records; confirm whether duplicates represent legitimate repeated events or ingestion errors.",
        "Duplicate primary keys detected": "Fix upstream key generation and enforce uniqueness; investigate merge/join logic.",
        "Constant column detected": "Drop constant features from training and feature pipelines.",
        "Near-constant column detected": "Consider dropping near-constant features or re-encoding/aggregating if meaningful.",
        "High-cardinality categorical column": "Use target encoding/hashing or reduce cardinality; validate IDs are not leaking label.",
        "Numeric outliers detected (robust MAD)": "Cap/winsorize outliers, validate units, or apply robust scalers; inspect extreme rows for corruption.",
        "Severe class imbalance": "Use stratified splitting, appropriate metrics, class weights, and consider resampling or data collection.",
        "Potential label leakage (high mutual information)": "Investigate suspicious features for post-outcome leakage; remove or rebuild features using only pre-outcome data.",
        "Numeric distribution drift detected": "Re-train with recent data, monitor drift, and align preprocessing; validate train/test split definitions.",
        "Categorical frequency drift detected": "Update category handling/encoders; add unknown category buckets; monitor for new categories over time.",
    }
    return mapping.get(issue_name, "")




def _coerce_report_types(report: dict) -> dict:
    """
    Defensive normalization: if the LLM returns a string where a list[str] is required,
    coerce it into a single-item list. If it returns None, coerce to empty list.
    """
    list_fields = [
        "key_risks",
        "recommended_actions",
        "assumptions_and_limits",
        "confidence_notes",
        "questions_for_data_owner",
    ]

    for k in list_fields:
        v = report.get(k)

        if v is None:
            report[k] = []
        elif isinstance(v, str):
            report[k] = [v]
        elif isinstance(v, list):
            # Ensure all elements are strings
            report[k] = [str(x) for x in v]
        else:
            # Unexpected type (dict/int/etc.)
            report[k] = [str(v)]

    # Ensure executive_summary is a string
    if "executive_summary" in report and not isinstance(report["executive_summary"], str):
        report["executive_summary"] = str(report["executive_summary"])

    return report


def _validate_report_schema(report: dict) -> None:
    if not isinstance(report, dict):
        raise ValueError("Report must be a JSON object")

    required = set(REPORT_SCHEMA["required"])
    allowed = set(REPORT_SCHEMA["allowed_keys"])

    missing = required - set(report.keys())
    if missing:
        raise ValueError(f"Report missing keys: {missing}")

    extra = set(report.keys()) - allowed
    if extra:
        raise ValueError(f"Report has extra keys: {extra}")

    # Basic type checks
    if not isinstance(report["executive_summary"], str):
        raise ValueError("executive_summary must be a string")

    for k in ["key_risks", "recommended_actions", "assumptions_and_limits", "confidence_notes", "questions_for_data_owner"]:
        if not isinstance(report[k], list) or not all(isinstance(x, str) for x in report[k]):
            raise ValueError(f"{k} must be a list of strings")
