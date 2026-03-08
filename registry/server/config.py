import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////app/registry/registry.db")
ARTIFACTS_DIR = os.getenv("ARTIFACTS_DIR", "/app/registry/artifacts")
