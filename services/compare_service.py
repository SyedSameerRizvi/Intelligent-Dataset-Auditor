import pandas as pd
from sqlalchemy.orm import Session
from app.db import models
from app.checks.drift import run_drift_checks


def compare_versions(db: Session, version_a_id: int, version_b_id: int) -> list[dict]:
    va = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == version_a_id).first()
    vb = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == version_b_id).first()
    if not va or not vb:
        return []

    df_a = _read(va.file_path)
    df_b = _read(vb.file_path)

    findings = run_drift_checks(df_a, df_b)
    return [
        {
            "finding_type": f.finding_type,
            "issue_name": f.issue_name,
            "severity": f.severity,
            "confidence": float(f.confidence),
            "description": f.description,
            "evidence": f.evidence,
        }
        for f in findings
    ]


def _read(path: str) -> pd.DataFrame:
    if path.lower().endswith(".csv"):
        return pd.read_csv(path)
    try:
        return pd.read_json(path, lines=True)
    except ValueError:
        return pd.read_json(path)
