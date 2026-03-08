"""
Питоновский клиент для сервиса model registry
"""

import os
import subprocess
from dataclasses import dataclass, field

import requests


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        return None


@dataclass
class RegistryClient:
    base_url: str
    _current_model_name: str | None = field(default=None, init=False, repr=False)
    _current_version: int | None = field(default=None, init=False, repr=False)

    def _url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}{path}"

    def _raise(self, resp: requests.Response):
        if not resp.ok:
            raise RuntimeError(f"Registry error {resp.status_code}: {resp.text}")

    # моделька

    def ensure_model(
        self,
        model_name: str,
        description: str | None = None,
        team: str | None = None,
    ) -> dict:
        """создаем модель, если она еще не существует (идемпотентно)."""
        resp = requests.get(self._url(f"/api/v1/models/{model_name}"))
        if resp.status_code == 404:
            resp = requests.post(
                self._url("/api/v1/models"),
                json={"name": model_name, "description": description, "team": team},
            )
            self._raise(resp)
        elif not resp.ok:
            self._raise(resp)
        return resp.json()

    def list_models(self) -> list[dict]:
        resp = requests.get(self._url("/api/v1/models"))
        self._raise(resp)
        return resp.json()

    def delete_model(self, model_name: str) -> None:
        resp = requests.delete(self._url(f"/api/v1/models/{model_name}"))
        self._raise(resp)

    # версия

    def create_version(
        self,
        model_name: str,
        model_type: str,
        parameters: dict | None = None,
        metrics: dict | None = None,
        author: str | None = None,
        git_commit: str | None = None,
        description: str | None = None,
        auto_git: bool = True,
    ) -> int:
        """регистрируем новую версию модели, возвращаем номер версии"""
        if auto_git and git_commit is None:
            git_commit = _git_commit()
        if author is None:
            author = os.getenv("USER") or os.getenv("USERNAME")

        resp = requests.post(
            self._url(f"/api/v1/models/{model_name}/versions"),
            json={
                "model_type": model_type,
                "parameters": parameters,
                "metrics": metrics,
                "author": author,
                "git_commit": git_commit,
                "description": description,
            },
        )
        self._raise(resp)
        data = resp.json()
        self._current_model_name = model_name
        self._current_version = data["version"]
        return data["version"]

    def log_metrics(self, model_name: str, version: int, metrics: dict) -> dict:
        """Добавить/обновить метрики существующей версии (merge, не перезапись)."""
        resp = requests.patch(
            self._url(f"/api/v1/models/{model_name}/versions/{version}"),
            json={"metrics": metrics},
        )
        self._raise(resp)
        return resp.json()

    def set_stage(self, model_name: str, version: int, stage: str):
        resp = requests.put(
            self._url(f"/api/v1/models/{model_name}/versions/{version}/stage"),
            json={"stage": stage},
        )
        self._raise(resp)
        return resp.json()

    def get_version(self, model_name: str, version: int) -> dict:
        resp = requests.get(
            self._url(f"/api/v1/models/{model_name}/versions/{version}")
        )
        self._raise(resp)
        return resp.json()

    def list_versions(self, model_name: str) -> list[dict]:
        resp = requests.get(self._url(f"/api/v1/models/{model_name}/versions"))
        self._raise(resp)
        return resp.json()

    def delete_version(self, model_name: str, version: int) -> None:
        resp = requests.delete(
            self._url(f"/api/v1/models/{model_name}/versions/{version}")
        )
        self._raise(resp)

    # артефакты

    def log_artifact(
        self,
        model_name: str,
        version: int,
        file_path: str,
        artifact_type: str | None = None,
    ):
        """загружаем локальный файл как артефакт"""
        filename = os.path.basename(file_path)
        params = {}
        if artifact_type:
            params["artifact_type"] = artifact_type
        with open(file_path, "rb") as f:
            resp = requests.post(
                self._url(
                    f"/api/v1/models/{model_name}/versions/{version}/artifacts"
                ),
                files={"file": (filename, f)},
                params=params,
            )
        self._raise(resp)
        return resp.json()

    def download_artifact(
        self, model_name: str, version: int, filename: str, dest_path: str
    ):
        """скачиваем артефакт в dest_path"""
        resp = requests.get(
            self._url(
                f"/api/v1/models/{model_name}/versions/{version}/artifacts/{filename}"
            ),
            stream=True,
        )
        self._raise(resp)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

    def list_artifacts(self, model_name: str, version: int) -> list[dict]:
        resp = requests.get(
            self._url(f"/api/v1/models/{model_name}/versions/{version}/artifacts")
        )
        self._raise(resp)
        return resp.json()

    def delete_artifact(self, model_name: str, version: int, filename: str) -> None:
        resp = requests.delete(
            self._url(
                f"/api/v1/models/{model_name}/versions/{version}/artifacts/{filename}"
            )
        )
        self._raise(resp)
