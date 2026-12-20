FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY packages/python/sura-common ./packages/python/sura-common
COPY services/files-api ./services/files-api

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir \
        ./packages/python/sura-common \
        ./services/files-api

# O alembic.ini fica na raiz do serviço.
WORKDIR /app/services/files-api

EXPOSE 8030

# Aplica as migrations antes de subir a API (TASK-INFRA-016). A rotina da
# quarentena usa a mesma imagem, com outro comando no Compose.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn files_api.main:app --host 0.0.0.0 --port 8030"]
