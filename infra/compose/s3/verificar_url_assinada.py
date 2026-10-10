"""Verifica URLs assinadas e o escopo da credencial de Arquivos (ADR-022). Requer boto3."""

import os
import sys
import time
import urllib.error
import urllib.request

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

endpoint = os.environ.get("S3_PUBLIC_ENDPOINT_URL", "http://localhost:9000")
bucket = os.environ["S3_BUCKET_ARQUIVOS"]
s3 = boto3.client(
    "s3",
    endpoint_url=endpoint,
    region_name=os.environ.get("S3_REGION", "us-east-1"),
    aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"],
    config=Config(signature_version="s3v4"),
)
falhas = []

url_escrita = s3.generate_presigned_url(
    "put_object", Params={"Bucket": bucket, "Key": "verificacao.txt"}, ExpiresIn=300
)
conteudo = b"arquivo ficticio de verificacao"
pedido = urllib.request.Request(url_escrita, data=conteudo, method="PUT")
with urllib.request.urlopen(pedido) as resposta:
    print(f"Escrita por URL assinada: HTTP {resposta.status}")

url_leitura = s3.generate_presigned_url(
    "get_object", Params={"Bucket": bucket, "Key": "verificacao.txt"}, ExpiresIn=300
)
with urllib.request.urlopen(url_leitura) as resposta:
    lido = resposta.read()
print(f"Leitura por URL assinada: {'conteúdo confere' if lido == conteudo else 'conteúdo diferente'}")
if lido != conteudo:
    falhas.append("leitura devolveu conteúdo diferente")

try:
    urllib.request.urlopen(url_leitura.replace("Signature=", "Signature=0"))
    falhas.append("assinatura adulterada foi aceita")
except urllib.error.HTTPError as erro:
    print(f"Assinatura adulterada: HTTP {erro.code}")

url_expirada = s3.generate_presigned_url(
    "get_object", Params={"Bucket": bucket, "Key": "verificacao.txt"}, ExpiresIn=1
)
time.sleep(2)
try:
    urllib.request.urlopen(url_expirada)
    falhas.append("URL expirada foi aceita")
except urllib.error.HTTPError as erro:
    print(f"URL expirada: HTTP {erro.code}")

try:
    s3.create_bucket(Bucket="bucket-nao-autorizado")
    falhas.append("credencial do Serviço de Arquivos criou bucket")
except ClientError as erro:
    print(f"Criação de bucket pelo Serviço de Arquivos: {erro.response['Error']['Code']}")

if falhas:
    print("FALHOU: " + "; ".join(falhas))
    sys.exit(1)
print("OK")
