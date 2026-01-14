from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from services.compare_service import compare_versions
from app.db import models

router = APIRouter()


@router.get("/compare/versions")
def compare(version_a_id: int, version_b_id: int, db: Session = Depends(get_db)):
    va = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == version_a_id).first()
    vb = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == version_b_id).first()
    if not va or not vb:
        raise HTTPException(status_code=404, detail="One or both versions not found")

    drift_findings = compare_versions(db, version_a_id, version_b_id)
    return {"version_a_id": version_a_id, "version_b_id": version_b_id, "drift_findings": drift_findings}
