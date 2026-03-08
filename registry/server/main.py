import os

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from registry.server import crud, schemas
from registry.server.database import Base, engine, get_db
from registry.server.storage import (
    save_artifact_bytes,
    delete_artifact_file,
    delete_version_dir,
    delete_model_dir,
)

# создаем таблицы при старте
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Model Registry", version="1.0.0")


# модели

@app.post("/api/v1/models", response_model=schemas.ModelResponse, status_code=201)
def create_model(data: schemas.ModelCreate, db: Session = Depends(get_db)):
    if crud.get_model_by_name(db, data.name):
        raise HTTPException(status_code=409, detail=f"Model '{data.name}' already exists")
    return crud.create_model(db, data)


@app.get("/api/v1/models", response_model=list[schemas.ModelResponse])
def list_models(db: Session = Depends(get_db)):
    return crud.list_models(db)


@app.get("/api/v1/models/{model_name}", response_model=schemas.ModelResponse)
def get_model(model_name: str, db: Session = Depends(get_db)):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    return model


@app.delete("/api/v1/models/{model_name}", status_code=204)
def delete_model(model_name: str, db: Session = Depends(get_db)):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    crud.delete_model(db, model)
    delete_model_dir(model_name)


# версии

@app.post(
    "/api/v1/models/{model_name}/versions",
    response_model=schemas.ModelVersionResponse,
    status_code=201,
)
def create_version(
    model_name: str,
    data: schemas.ModelVersionCreate,
    db: Session = Depends(get_db),
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    return crud.create_version(db, model, data)


@app.get(
    "/api/v1/models/{model_name}/versions",
    response_model=list[schemas.ModelVersionResponse],
)
def list_versions(model_name: str, db: Session = Depends(get_db)):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    return crud.list_versions(db, model)


@app.get(
    "/api/v1/models/{model_name}/versions/{version}",
    response_model=schemas.ModelVersionResponse,
)
def get_version(model_name: str, version: int, db: Session = Depends(get_db)):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    return ver


@app.patch(
    "/api/v1/models/{model_name}/versions/{version}",
    response_model=schemas.ModelVersionResponse,
)
def patch_version(
    model_name: str,
    version: int,
    data: schemas.ModelVersionPatch,
    db: Session = Depends(get_db),
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    return crud.patch_version(db, ver, data)


@app.put(
    "/api/v1/models/{model_name}/versions/{version}/stage",
    response_model=schemas.ModelVersionResponse,
)
def update_stage(
    model_name: str,
    version: int,
    data: schemas.StageUpdate,
    db: Session = Depends(get_db),
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    return crud.update_stage(db, ver, data.stage)


@app.delete(
    "/api/v1/models/{model_name}/versions/{version}",
    status_code=204,
)
def delete_version(
    model_name: str, version: int, db: Session = Depends(get_db)
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    crud.delete_version(db, ver)
    delete_version_dir(model_name, version)


# артефакты

@app.post(
    "/api/v1/models/{model_name}/versions/{version}/artifacts",
    response_model=schemas.ArtifactResponse,
    status_code=201,
)
async def upload_artifact(
    model_name: str,
    version: int,
    file: UploadFile = File(...),
    artifact_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")

    data = await file.read()
    file_path = save_artifact_bytes(model_name, version, file.filename, data)

    artifact = crud.upsert_artifact(
        db=db,
        version_obj=ver,
        filename=file.filename,
        artifact_type=artifact_type,
        file_path=file_path,
        file_size=len(data),
    )
    return artifact


@app.get(
    "/api/v1/models/{model_name}/versions/{version}/artifacts",
    response_model=list[schemas.ArtifactResponse],
)
def list_artifacts(model_name: str, version: int, db: Session = Depends(get_db)):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    return ver.artifacts


@app.get(
    "/api/v1/models/{model_name}/versions/{version}/artifacts/{filename}",
)
def download_artifact(
    model_name: str, version: int, filename: str, db: Session = Depends(get_db)
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    artifact = crud.get_artifact(db, ver, filename)
    if not artifact or not os.path.exists(artifact.file_path):
        raise HTTPException(status_code=404, detail=f"Artifact '{filename}' not found")
    return FileResponse(artifact.file_path, filename=filename)


@app.delete(
    "/api/v1/models/{model_name}/versions/{version}/artifacts/{filename}",
    status_code=204,
)
def delete_artifact(
    model_name: str, version: int, filename: str, db: Session = Depends(get_db)
):
    model = crud.get_model_by_name(db, model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    ver = crud.get_version(db, model, version)
    if not ver:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    artifact = crud.get_artifact(db, ver, filename)
    if not artifact:
        raise HTTPException(status_code=404, detail=f"Artifact '{filename}' not found")
    delete_artifact_file(artifact.file_path)
    crud.delete_artifact(db, artifact)
