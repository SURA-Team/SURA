FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY packages/python/sura-common ./packages/python/sura-common
COPY services/notifications-api ./services/notifications-api

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir \
        ./packages/python/sura-common \
        ./services/notifications-api

# O alembic.ini fica na raiz do serviço.
WORKDIR /app/services/notifications-api

EXPOSE 8060

# Aplica as migrations antes de subir a API (TASK-INFRA-015).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn notifications_api.main:app --host 0.0.0.0 --port 8060"]
