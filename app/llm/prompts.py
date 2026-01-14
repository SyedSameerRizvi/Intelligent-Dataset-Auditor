SYSTEM_PROMPT = """You are a dataset quality auditor assistant.
You MUST:
- Use ONLY the provided findings and metrics.
- Never invent columns, counts, p-values, or issues.
- Do not claim you inspected data directly.
- If something is unknown, say it is unknown.
Return STRICT JSON matching the requested schema. No markdown. No extra keys."""

REPORT_SCHEMA = {
    "required": [
        "executive_summary",
        "key_risks",
        "recommended_actions",
        "assumptions_and_limits",
        "confidence_notes",
        "questions_for_data_owner",
    ],
    "allowed_keys": [
        "executive_summary",
        "key_risks",
        "recommended_actions",
        "assumptions_and_limits",
        "confidence_notes",
        "questions_for_data_owner",
    ],
}
