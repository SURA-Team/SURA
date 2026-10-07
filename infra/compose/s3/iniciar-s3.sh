#!/bin/sh
# Inicia o armazenamento compatível com S3 do ambiente local (ADR-022).
#
# Gera a configuração de identidades do SeaweedFS a partir das variáveis do
# infra/compose/.env, para que nenhuma credencial fique em arquivo versionado:
# - S3_ROOT_*: administrador, usado apenas para preparar o ambiente;
# - S3_ACCESS_KEY_ID: usuário do Serviço de Arquivos, restrito ao próprio bucket.
set -eu

config=/tmp/s3-identidades.json

cat > "${config}" <<JSON
{
  "identities": [
    {
      "name": "administrador",
      "credentials": [
        {"accessKey": "${S3_ROOT_USER}", "secretKey": "${S3_ROOT_PASSWORD}"}
      ],
      "actions": ["Admin", "Read", "Write", "List", "Tagging"]
    },
    {
      "name": "servico-arquivos",
      "credentials": [
        {"accessKey": "${S3_ACCESS_KEY_ID}", "secretKey": "${S3_SECRET_ACCESS_KEY}"}
      ],
      "actions": [
        "Read:${S3_BUCKET_ARQUIVOS}",
        "Write:${S3_BUCKET_ARQUIVOS}",
        "List:${S3_BUCKET_ARQUIVOS}",
        "Tagging:${S3_BUCKET_ARQUIVOS}"
      ]
    }
  ]
}
JSON

exec /entrypoint.sh server \
    -dir=/data \
    -ip=s3 \
    -ip.bind=0.0.0.0 \
    -master.volumeSizeLimitMB=128 \
    -s3 \
    -s3.port=9000 \
    -s3.config="${config}"
