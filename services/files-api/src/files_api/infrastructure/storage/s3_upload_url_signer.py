"""URL assinada de escrita no armazenamento compativel com S3 (ADR-003 e ADR-015).

A URL e de `PUT` e assina `Content-Type` e `Content-Length`: o cliente envia o
binario com exatamente o tipo e o tamanho declarados na criacao do registro, e o
armazenamento recusa qualquer outro. Assim o limite de 10 MB validado na criacao vale
tambem para o envio, sem que o binario passe pelo servico.

A assinatura e calculada localmente, sem chamada de rede ao armazenamento.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from files_api.application.ports.upload_url_signer import SignedUrl


class S3UploadUrlSigner:
    """Assina o `PutObject` do registro no bucket de arquivos."""

    def __init__(
        self,
        s3_client: Any,
        bucket: str,
        expires_in_seconds: int,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        if expires_in_seconds <= 0:
            raise ValueError("expires_in_seconds deve ser positivo.")

        self._s3_client = s3_client
        self._bucket = bucket
        self._expires_in_seconds = expires_in_seconds
        self._clock = clock

    def sign_upload(self, storage_key: str, content_type: str, size_bytes: int) -> SignedUrl:
        signed_at = self._clock()
        url = self._s3_client.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self._bucket,
                "Key": storage_key,
                "ContentType": content_type,
                "ContentLength": size_bytes,
            },
            ExpiresIn=self._expires_in_seconds,
            HttpMethod="PUT",
        )

        return SignedUrl(
            url=url,
            expires_at=signed_at + timedelta(seconds=self._expires_in_seconds),
        )
