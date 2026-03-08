# Model Registry

Реализация Model Registry для хранения и версионирования ML-моделей с нуля.

## Запуск

```bash
docker-compose up --build
```

Поднимает два сервиса:
- **registry** (порт 8080): FastAPI-сервер с REST API и Swagger UI (`http://localhost:8080/docs`)
- **ml_pipeline**: обучает модель и регистрирует её в registry

## Архитектура

Подробное описание проблем, требований, архитектуры, API и схемы БД в [REPORT.md](REPORT.md).
