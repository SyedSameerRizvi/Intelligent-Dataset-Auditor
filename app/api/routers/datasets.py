import json
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.db import models
from app.ingestion.parser import read_csv_bytes, read_json_bytes
from services.storage import sha256_bytes, write_bytes_atomic
from services.dataset_service import create_dataset_if_missing, create_version, get_schema_snapshot, get_profile_summary

router = APIRouter()


@router.post("/datasets/upload")
async def upload_dataset(
    name: str = Query(..., description="Dataset name (logical identifier)"),
    version_tag: str = Query("v1", description="Version tag for this upload"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    fname = file.filename.lower()
    if not (fname.endswith(".csv") or fname.endswith(".json") or fname.endswith(".jsonl")):
        raise HTTPException(status_code=400, detail="Unsupported file type. Use .csv, .json, or .jsonl")

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Max {settings.max_upload_mb} MB")

    file_hash = sha256_bytes(content)

    # Parse into DF for schema snapshot
    try:
        if fname.endswith(".csv"):
            df = read_csv_bytes(content)
        else:
            df = read_json_bytes(content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Parse failed: {e}")

    dataset = create_dataset_if_missing(db, name=name)
    stored_path = write_bytes_atomic("data", f"{dataset.id}_{version_tag}_{file.filename}", content)

    version = create_version(
        db=db,
        dataset=dataset,
        version_tag=version_tag,
        file_path=stored_path,
        file_sha256=file_hash,
        df=df,
    )

    return {
        "dataset": {"id": dataset.id, "name": dataset.name},
        "version": {"id": version.id, "version_tag": version.version_tag, "file_sha256": version.file_sha256},
        "schema_snapshot": json.loads(version.schema_snapshot_json),
        "profile_summary": json.loads(version.profile_summary_json),
    }


@router.get("/datasets")
def list_datasets(db: Session = Depends(get_db), limit: int = 50, offset: int = 0):
    q = db.query(models.Dataset).order_by(models.Dataset.id.desc()).offset(offset).limit(limit)
    items = [{"id": d.id, "name": d.name, "created_at": d.created_at.isoformat()} for d in q.all()]
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/datasets/{dataset_id}/versions")
def list_versions(dataset_id: int, db: Session = Depends(get_db), limit: int = 50, offset: int = 0):
    q = (
        db.query(models.DatasetVersion)
        .filter(models.DatasetVersion.dataset_id == dataset_id)
        .order_by(models.DatasetVersion.id.desc())
        .offset(offset)
        .limit(limit)
    )
    items = []
    for v in q.all():
        items.append(
            {
                "id": v.id,
                "version_tag": v.version_tag,
                "created_at": v.created_at.isoformat(),
                "file_sha256": v.file_sha256,
            }
        )
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/dataset-versions/{version_id}/schema")
def get_schema(version_id: int, db: Session = Depends(get_db)):
    v = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == version_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Dataset version not found")
    return {"version_id": v.id, "schema_snapshot": get_schema_snapshot(v), "profile_summary": get_profile_summary(v)}
