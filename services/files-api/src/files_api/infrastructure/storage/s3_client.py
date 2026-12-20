"""Cliente boto3 do armazenamento compativel com S3."""

from __future__ import annotations

from typing import Any

import boto3
from botocore.client import Config


def create_s3_client(
    endpoint_url: str,
    region: str,
    access_key_id: str,
    secret_access_key: str,
) -> Any:
    """Cria o cliente S3 com assinatura SigV4 e enderecamento por caminho.

    Sem `endpoint_url`, o cliente usa o S3 da AWS. Sem chaves, usa a cadeia padrao de
    credenciais do boto3, como o papel da tarefa no ECS (ADR-002). O enderecamento por
    caminho funciona no S3 da AWS e no armazenamento local do ADR-022.
    """

    return boto3.client(
        "s3",
        endpoint_url=endpoint_url or None,
        region_name=region,
        aws_access_key_id=access_key_id or None,
        aws_secret_access_key=secret_access_key or None,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )
