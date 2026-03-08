from datetime import datetime
from typing import Literal

from pydantic import BaseModel


# модель

class ModelCreate(BaseModel):
    name: str
    description: str | None = None
    team: str | None = None


class ModelResponse(BaseModel):
    id: int
    name: str
    description: str | None
    team: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ModelVersion 

VALID_STAGES = {"none", "staging", "production", "archived"}


class ModelVersionCreate(BaseModel):
    model_type: str
    parameters: dict | None = None
    metrics: dict | None = None
    author: str | None = None
    git_commit: str | None = None
    description: str | None = None


class ModelVersionPatch(BaseModel):
    """частичное обновление версии. Все поля опциональны"""
    metrics: dict | None = None
    description: str | None = None


class StageUpdate(BaseModel):
    stage: Literal["none", "staging", "production", "archived"]


class ModelVersionResponse(BaseModel):
    id: int
    model_id: int
    version: int
    model_type: str
    parameters: dict | None
    metrics: dict | None
    stage: str
    author: str | None
    git_commit: str | None
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# артефакт

class ArtifactResponse(BaseModel):
    id: int
    model_version_id: int
    filename: str
    artifact_type: str | None
    file_size: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
