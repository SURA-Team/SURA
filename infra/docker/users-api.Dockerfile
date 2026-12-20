FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY packages/python/sura-common ./packages/python/sura-common
COPY services/users-api ./services/users-api

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir \
        ./packages/python/sura-common \
        ./services/users-api

WORKDIR /app/services/users-api

EXPOSE 8020

CMD ["uvicorn", "users_api.main:app", "--host", "0.0.0.0", "--port", "8020"]
