from fastapi import APIRouter
from pydantic import BaseModel, Field
from services.rules_service import upsert_rules, get_rules

router = APIRouter()


class RulesPayload(BaseModel):
    # Example:
    # {"columns": {"age": {"min": 0, "max": 120}, "country": {"allowed": ["US","CA"]}}}
    columns: dict = Field(default_factory=dict)


@router.put("/rules/{dataset_id}")
def put_rules(dataset_id: int, payload: RulesPayload):
    upsert_rules(dataset_id, payload.model_dump())
    return {"dataset_id": dataset_id, "rules": get_rules(dataset_id)}


@router.get("/rules/{dataset_id}")
def read_rules(dataset_id: int):
    return {"dataset_id": dataset_id, "rules": get_rules(dataset_id)}
