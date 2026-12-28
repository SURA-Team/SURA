"""URL assinada de leitura no armazenamento compativel com S3 (ADR-003 e ADR-015).

A URL e de `GET`, vale 15 minutos e e calculada localmente, sem chamada de rede ao
armazenamento. Depois da validade, o proprio armazenamento recusa a URL.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import READ_URL_TTL


class S3ReadUrlSigner:
    """Assina o `GetObject` do registro no bucket de arquivos."""

    def __init__(
        self,
        s3_client: Any,
        bucket: str,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._s3_client = s3_client
        self._bucket = bucket
        self._clock = clock

    def sign_read(self, storage_key: str) -> SignedUrl:
        signed_at = self._clock()
        url = self._s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": storage_key},
            ExpiresIn=int(READ_URL_TTL.total_seconds()),
            HttpMethod="GET",
        )

        return SignedUrl(url=url, expires_at=signed_at + READ_URL_TTL)
