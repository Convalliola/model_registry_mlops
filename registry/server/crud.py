from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from registry.server import models, schemas


# модели

def create_model(db: Session, data: schemas.ModelCreate) -> models.Model:
    obj = models.Model(**data.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_model_by_name(db: Session, name: str) -> models.Model | None:
    return db.query(models.Model).filter(models.Model.name == name).first()


def list_models(db: Session) -> list[models.Model]:
    return db.query(models.Model).order_by(models.Model.created_at.desc()).all()


def delete_model(db: Session, model: models.Model) -> None:
    db.delete(model)
    db.commit()


# версии

_MAX_VERSION_RETRIES = 3


def create_version(
    db: Session, model: models.Model, data: schemas.ModelVersionCreate
) -> models.ModelVersion:
    for attempt in range(_MAX_VERSION_RETRIES):
        next_version = (
            db.query(func.coalesce(func.max(models.ModelVersion.version), 0) + 1)
            .filter(models.ModelVersion.model_id == model.id)
            .scalar()
        )
        obj = models.ModelVersion(
            model_id=model.id, version=next_version, **data.model_dump()
        )
        db.add(obj)
        try:
            db.commit()
            db.refresh(obj)
            return obj
        except IntegrityError:
            db.rollback()
            if attempt == _MAX_VERSION_RETRIES - 1:
                raise
    raise RuntimeError("Failed to allocate version number")


def get_version(
    db: Session, model: models.Model, version: int
) -> models.ModelVersion | None:
    return (
        db.query(models.ModelVersion)
        .filter(
            models.ModelVersion.model_id == model.id,
            models.ModelVersion.version == version,
        )
        .first()
    )


def list_versions(db: Session, model: models.Model) -> list[models.ModelVersion]:
    return (
        db.query(models.ModelVersion)
        .filter(models.ModelVersion.model_id == model.id)
        .order_by(models.ModelVersion.version.desc())
        .all()
    )


def update_stage(
    db: Session, version_obj: models.ModelVersion, stage: str
) -> models.ModelVersion:
    version_obj.stage = stage
    db.commit()
    db.refresh(version_obj)
    return version_obj


def patch_version(
    db: Session, version_obj: models.ModelVersion, data: schemas.ModelVersionPatch
) -> models.ModelVersion:
    if data.metrics is not None:
        current = version_obj.metrics or {}
        version_obj.metrics = {**current, **data.metrics}
    if data.description is not None:
        version_obj.description = data.description
    db.commit()
    db.refresh(version_obj)
    return version_obj


def delete_version(db: Session, version_obj: models.ModelVersion) -> None:
    db.delete(version_obj)
    db.commit()


# артефакты

def upsert_artifact(
    db: Session,
    version_obj: models.ModelVersion,
    filename: str,
    artifact_type: str | None,
    file_path: str,
    file_size: int | None,
) -> models.Artifact:
    """Создать артефакт или обновить существующий с тем же filename."""
    existing = get_artifact(db, version_obj, filename)
    if existing:
        existing.artifact_type = artifact_type
        existing.file_path = file_path
        existing.file_size = file_size
        db.commit()
        db.refresh(existing)
        return existing
    obj = models.Artifact(
        model_version_id=version_obj.id,
        filename=filename,
        artifact_type=artifact_type,
        file_path=file_path,
        file_size=file_size,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_artifact(
    db: Session, version_obj: models.ModelVersion, filename: str
) -> models.Artifact | None:
    return (
        db.query(models.Artifact)
        .filter(
            models.Artifact.model_version_id == version_obj.id,
            models.Artifact.filename == filename,
        )
        .first()
    )


def delete_artifact(db: Session, artifact: models.Artifact) -> None:
    db.delete(artifact)
    db.commit()
