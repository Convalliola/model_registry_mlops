FROM python:3.12-slim

COPY registry/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

WORKDIR /app
COPY . .

CMD ["uvicorn", "registry.server.main:app", "--host", "0.0.0.0", "--port", "8080"]
