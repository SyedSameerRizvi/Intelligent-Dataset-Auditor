import json
from datetime import datetime
from sqlalchemy.orm import Session

import pandas as pd

from app.db import models
from app.checks.schema_integrity import run_schema_integrity_checks
from app.checks.distribution import run_distribution_checks
from app.checks.supervised import run_supervised_checks
from app.scoring.risk import compute_overall_risk_score
from app.llm.reporter import generate_grounded_report


def create_audit(db: Session, version_id: int, parameters: dict) -> models.AuditRun:
    audit = models.AuditRun(
        version_id=version_id,
        status="PENDING",
        parameters_json=json.dumps(parameters, separators=(",", ":")),
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return audit


def run_audit(db: Session, audit_id: int) -> None:
    audit = db.query(models.AuditRun).filter(models.AuditRun.id == audit_id).first()
    if not audit:
        return

    audit.status = "RUNNING"
    db.commit()

    version = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == audit.version_id).first()
    if not version:
        audit.status = "FAILED"
        db.commit()
        return

    params = json.loads(audit.parameters_json)
    label_col = params.get("label_column")
    pk_col = params.get("primary_key")

    df = _read_dataframe(version.file_path)

    findings_out = []
    findings_out.extend(run_schema_integrity_checks(df, pk_column=pk_col))
    findings_out.extend(run_distribution_checks(df))
    if label_col:
        findings_out.extend(run_supervised_checks(df, label_col=label_col))

    # Persist findings
    for f in findings_out:
        db.add(
            models.Finding(
                audit_id=audit.id,
                finding_type=f.finding_type,
                issue_name=f.issue_name,
                severity=f.severity,
                confidence=float(f.confidence),
                description=f.description,
                evidence_json=json.dumps(f.evidence, separators=(",", ":")),
            )
        )
    db.commit()

    overall = compute_overall_risk_score(findings_out)
    audit.overall_risk_score = overall
    audit.status = "COMPLETED"
    audit.completed_at = datetime.utcnow()
    db.commit()

    # Generate grounded report JSON (LLM optional; currently deterministic fallback)
    findings_for_llm = [
        {
            "finding_type": f.finding_type,
            "issue_name": f.issue_name,
            "severity": f.severity,
            "confidence": float(f.confidence),
            "description": f.description,
            "evidence": f.evidence,
        }
        for f in findings_out
    ]
    report, meta = generate_grounded_report(findings_for_llm, overall_risk_score=overall)

    db.add(
        models.LLMReport(
            audit_id=audit.id,
            report_json=json.dumps(report, ensure_ascii=False, separators=(",", ":")),
            model_metadata_json=json.dumps(meta, separators=(",", ":")),
        )
    )
    db.commit()


def _read_dataframe(file_path: str) -> pd.DataFrame:
    if file_path.lower().endswith(".csv"):
        return pd.read_csv(file_path)
    if file_path.lower().endswith(".json") or file_path.lower().endswith(".jsonl"):
        # pandas can handle json lines with lines=True
        try:
            return pd.read_json(file_path, lines=True)
        except ValueError:
            return pd.read_json(file_path)
    raise ValueError("Unsupported file type")
