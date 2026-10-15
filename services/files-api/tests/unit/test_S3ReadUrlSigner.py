"""URL assinada de leitura, gerada pelo boto3 sem chamada de rede."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

from files_api.infrastructure.storage import S3ReadUrlSigner, create_s3_client

SIGNED_AT = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)


def _signer() -> S3ReadUrlSigner:
    return S3ReadUrlSigner(
        s3_client=create_s3_client(
            endpoint_url="http://localhost:9000",
            region="us-east-1",
            access_key_id="chave",
            secret_access_key="segredo",
        ),
        bucket="sura-arquivos",
        clock=lambda: SIGNED_AT,
    )


def test_UrlDeGetNoBucketValePor15Minutos() -> None:
    signed = _signer().sign_read("file-1")

    url = urlparse(signed.url)
    query = parse_qs(url.query)
    assert url.netloc == "localhost:9000"
    assert url.path == "/sura-arquivos/file-1"
    assert query["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    # 900 segundos: o armazenamento recusa a URL depois de 15 minutos (ADR-015).
    assert query["X-Amz-Expires"] == ["900"]
    assert query["X-Amz-SignedHeaders"] == ["host"]


def test_FimDaValidadeEInformadoEmUtc() -> None:
    assert _signer().sign_read("file-1").expires_at == datetime(2026, 10, 12, 9, 15, tzinfo=UTC)
