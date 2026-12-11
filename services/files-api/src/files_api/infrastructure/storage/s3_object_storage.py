"""Acesso aos objetos do bucket de arquivos, pelo endereco interno do armazenamento."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import ClientError

# Codigos com que o S3 e o armazenamento local respondem a um objeto inexistente.
_NOT_FOUND_CODES = frozenset({"NoSuchKey", "404", "NotFound"})


class S3ObjectStorage:
    """Le, grava e remove objetos com as credenciais do Servico de Arquivos."""

    def __init__(self, s3_client: Any, bucket: str) -> None:
        self._s3_client = s3_client
        self._bucket = bucket

    def read(self, storage_key: str) -> bytes | None:
        try:
            response = self._s3_client.get_object(Bucket=self._bucket, Key=storage_key)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
                return None
            raise

        body = response["Body"]
        try:
            return body.read()
        finally:
            body.close()

    def exists(self, storage_key: str) -> bool:
        # So o cabecalho do objeto: confirma o envio sem trazer ate 25 MB.
        try:
            self._s3_client.head_object(Bucket=self._bucket, Key=storage_key)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
                return False
            raise
        return True

    def write(self, storage_key: str, content: bytes, content_type: str) -> None:
        self._s3_client.put_object(
            Bucket=self._bucket,
            Key=storage_key,
            Body=content,
            ContentType=content_type,
        )

    def delete(self, storage_key: str) -> None:
        # O S3 responde sucesso tambem para objeto inexistente: a remocao e idempotente.
        self._s3_client.delete_object(Bucket=self._bucket, Key=storage_key)
