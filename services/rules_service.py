# Minimal placeholder. We will extend this to persist column rules and apply them in checks.
# For now, it keeps the API stable.
from sqlalchemy.orm import Session

_RULES: dict[str, dict] = {}


def upsert_rules(dataset_id: int, rules: dict) -> None:
    _RULES[str(dataset_id)] = rules


def get_rules(dataset_id: int) -> dict:
    return _RULES.get(str(dataset_id), {})
