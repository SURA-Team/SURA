#!/bin/sh
# Cria os buckets do Serviço de Arquivos no armazenamento local (ADR-022):
# S3_BUCKET_QUARENTENA recebe os envios até a verificação do ADR-023, e
# S3_BUCKET_ARQUIVOS guarda só o conteúdo liberado (TASK-ARQ-002).
# É idempotente: pode rodar a cada "up" sem duplicar nada.
set -eu

existentes=$(echo "s3.bucket.list" | weed shell -master=s3:9333 2>/dev/null || true)

for bucket in "${S3_BUCKET_ARQUIVOS}" "${S3_BUCKET_QUARENTENA}"; do
    if echo "${existentes}" | grep -qw "${bucket}"; then
        echo "Bucket ${bucket} já existe."
        continue
    fi
    echo "s3.bucket.create -name ${bucket}" | weed shell -master=s3:9333
    echo "Bucket ${bucket} criado."
done
