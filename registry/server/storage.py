import os
import shutil

from registry.server.config import ARTIFACTS_DIR


def artifact_dir(model_name: str, version: int) -> str:
    path = os.path.join(ARTIFACTS_DIR, model_name, str(version))
    os.makedirs(path, exist_ok=True)
    return path


def save_artifact(model_name: str, version: int, filename: str, src_path: str) -> str:
    """копируем файл в хранилище артефактов, возвращаем путь к нему"""
    dest_dir = artifact_dir(model_name, version)
    dest_path = os.path.join(dest_dir, filename)
    shutil.copy2(src_path, dest_path)
    return dest_path


def save_artifact_bytes(
    model_name: str, version: int, filename: str, data: bytes
) -> str:
    """записываем raw bytes в хранилище артефактов и возвращаем путь"""
    dest_dir = artifact_dir(model_name, version)
    dest_path = os.path.join(dest_dir, filename)
    with open(dest_path, "wb") as f:
        f.write(data)
    return dest_path


def delete_artifact_file(file_path: str) -> None:
    if os.path.exists(file_path):
        os.remove(file_path)


def delete_version_dir(model_name: str, version: int) -> None:
    path = os.path.join(ARTIFACTS_DIR, model_name, str(version))
    if os.path.isdir(path):
        shutil.rmtree(path)


def delete_model_dir(model_name: str) -> None:
    path = os.path.join(ARTIFACTS_DIR, model_name)
    if os.path.isdir(path):
        shutil.rmtree(path)
