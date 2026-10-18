#!/bin/sh
# Gera as identidades do SeaweedFS a partir do .env, sem credencial versionada (ADR-022).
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
        "Tagging:${S3_BUCKET_ARQUIVOS}",
        "Read:${S3_BUCKET_QUARENTENA}",
        "Write:${S3_BUCKET_QUARENTENA}",
        "List:${S3_BUCKET_QUARENTENA}",
        "Tagging:${S3_BUCKET_QUARENTENA}"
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
