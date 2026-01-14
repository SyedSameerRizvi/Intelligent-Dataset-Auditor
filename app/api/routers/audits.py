import json
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db import models
from services.audit_service import create_audit, run_audit

router = APIRouter()


class AuditStartRequest(BaseModel):
    label_column: str | None = Field(default=None)
    primary_key: str | None = Field(default=None)


@router.post("/audits/start/{version_id}")
def start_audit(
    version_id: int,
    req: AuditStartRequest,
    bg: BackgroundTasks,
    db: Session = Depends(get_db),
):
    v = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == version_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Dataset version not found")

    audit = create_audit(db, version_id=version_id, parameters=req.model_dump())
    bg.add_task(_run_audit_background, audit.id)
    return {"audit_id": audit.id, "status": audit.status}


def _run_audit_background(audit_id: int) -> None:
    # Create a fresh DB session for background task
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        run_audit(db, audit_id=audit_id)
    finally:
        db.close()


@router.get("/audits/{audit_id}/status")
def audit_status(audit_id: int, db: Session = Depends(get_db)):
    a = db.query(models.AuditRun).filter(models.AuditRun.id == audit_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Audit not found")
    return {
        "audit_id": a.id,
        "status": a.status,
        "overall_risk_score": a.overall_risk_score,
        "created_at": a.created_at.isoformat(),
        "completed_at": a.completed_at.isoformat() if a.completed_at else None,
    }


@router.get("/audits/{audit_id}/findings")
def audit_findings(audit_id: int, db: Session = Depends(get_db)):
    a = db.query(models.AuditRun).filter(models.AuditRun.id == audit_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Audit not found")

    rows = db.query(models.Finding).filter(models.Finding.audit_id == audit_id).all()
    items = []
    for r in rows:
        items.append(
            {
                "finding_type": r.finding_type,
                "issue_name": r.issue_name,
                "severity": r.severity,
                "confidence": float(r.confidence),
                "description": r.description,
                "evidence": json.loads(r.evidence_json),
            }
        )
    return {"audit_id": audit_id, "items": items}


@router.get("/audits/{audit_id}/report")
def audit_report(audit_id: int, db: Session = Depends(get_db)):
    a = db.query(models.AuditRun).filter(models.AuditRun.id == audit_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Audit not found")

    rep = db.query(models.LLMReport).filter(models.LLMReport.audit_id == audit_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found (audit may still be running)")

    return {"audit_id": audit_id, "report": json.loads(rep.report_json), "model_metadata": json.loads(rep.model_metadata_json)}
