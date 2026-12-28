FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY packages/python/sura-common ./packages/python/sura-common
COPY services/auth-api ./services/auth-api

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir \
        ./packages/python/sura-common \
        ./services/auth-api

EXPOSE 8000

# Um worker só. Sem JWT_PRIVATE_KEY_FILE e sem o Secrets Manager, a chave temporária do
# access token é gerada por processo: com --workers N, cada worker teria a sua, e os tokens
# seriam recusados de forma intermitente. Para mais de um worker, use o PEM ou o Secrets
# Manager, que dão a mesma chave a todos (TASK-AUTH-014).
CMD ["uvicorn", "auth_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
