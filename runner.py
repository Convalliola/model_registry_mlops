import os
from scripts import evaluate, process_data, train
from registry.client.client import RegistryClient

REGISTRY_URL = os.getenv("REGISTRY_URL", "http://registry:8080")
MODEL_NAME = os.getenv("MODEL_NAME", "income_classifier")
TEAM = os.getenv("TEAM", "mlds_1")
AUTHOR = os.getenv("USER") or os.getenv("USERNAME", "unknown")

if __name__ == '__main__':
    client = RegistryClient(base_url=REGISTRY_URL)

    # 1) убеждаемся что модель зарегистрирована (создаём если нет)
    client.ensure_model(
        model_name=MODEL_NAME,
        description="Binary classifier: income > 50K (adult-census-income dataset)",
        team=TEAM,
    )

    # 2) обрабатываем данные
    data_params = process_data()

    # 3) обучаем модель
    model_type, train_params = train()

    # 4) оцениваем модель, получаем метрики и пути артефактов
    metrics, artifact_paths = evaluate()

    # 5) регистрируем новую версию в registry
    version = client.create_version(
        model_name=MODEL_NAME,
        model_type=model_type,
        parameters={**train_params, **data_params},
        metrics=metrics,
        author=AUTHOR,
        auto_git=True,
    )
    print(f"Зарегистрирована версия {version} модели '{MODEL_NAME}'")

    # 6) загружаем артефакты
    artifact_type_map = {
        'model': 'model',
        'report': 'report',
        'confusion_matrix': 'plot',
        'errors': 'data',
    }
    for key, path in artifact_paths.items():
        if os.path.exists(path):
            client.log_artifact(
                model_name=MODEL_NAME,
                version=version,
                file_path=path,
                artifact_type=artifact_type_map.get(key),
            )
            print(f"Загружен артефакт: {path}")

    # 7) переводим в staging
    client.set_stage(model_name=MODEL_NAME, version=version, stage="staging")
    print(f"Версия {version} переведена в stage=staging")
    print(f"Посмотреть: {REGISTRY_URL}/api/v1/models/{MODEL_NAME}/versions/{version}")
    print(f"Swagger UI: {REGISTRY_URL}/docs")
