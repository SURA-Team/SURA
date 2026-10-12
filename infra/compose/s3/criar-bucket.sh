#!/bin/sh
# Cria o bucket do Serviço de Arquivos no armazenamento local (ADR-022).
# É idempotente: pode rodar a cada "up" sem duplicar nada.
set -eu

if echo "s3.bucket.list" | weed shell -master=s3:9333 2>/dev/null | grep -qw "${S3_BUCKET_ARQUIVOS}"; then
    echo "Bucket ${S3_BUCKET_ARQUIVOS} já existe."
    exit 0
fi

echo "s3.bucket.create -name ${S3_BUCKET_ARQUIVOS}" | weed shell -master=s3:9333
echo "Bucket ${S3_BUCKET_ARQUIVOS} criado."
