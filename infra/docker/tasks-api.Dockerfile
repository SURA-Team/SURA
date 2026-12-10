FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY packages/python/sura-common ./packages/python/sura-common
COPY services/tasks-api ./services/tasks-api

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir \
        ./packages/python/sura-common \
        ./services/tasks-api

# O alembic.ini fica na raiz do serviço.
WORKDIR /app/services/tasks-api

EXPOSE 8050

# Aplica as migrations antes de subir a API (TASK-INFRA-015).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn tasks_api.main:app --host 0.0.0.0 --port 8050"]
