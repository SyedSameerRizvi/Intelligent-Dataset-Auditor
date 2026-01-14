import json
from sqlalchemy.orm import Session

from app.db import models
from app.ingestion.profiling import infer_schema, profile_summary, dumps


def create_dataset_if_missing(db: Session, name: str) -> models.Dataset:
    ds = db.query(models.Dataset).filter(models.Dataset.name == name).first()
    if ds:
        return ds
    ds = models.Dataset(name=name)
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


def create_version(
    db: Session,
    dataset: models.Dataset,
    version_tag: str,
    file_path: str,
    file_sha256: str,
    df,
) -> models.DatasetVersion:
    schema = infer_schema(df)
    profile = profile_summary(df)

    v = models.DatasetVersion(
        dataset_id=dataset.id,
        version_tag=version_tag,
        file_path=file_path,
        file_sha256=file_sha256,
        schema_snapshot_json=dumps(schema),
        profile_summary_json=dumps(profile),
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return v


def get_schema_snapshot(version: models.DatasetVersion) -> dict:
    return json.loads(version.schema_snapshot_json)


def get_profile_summary(version: models.DatasetVersion) -> dict:
    return json.loads(version.profile_summary_json)
