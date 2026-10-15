"""URL assinada de escrita, gerada pelo boto3 sem chamada de rede."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

import pytest

from files_api.infrastructure.storage import S3UploadUrlSigner, create_s3_client

SIGNED_AT = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)


def _signer(expires_in_seconds: int = 600, endpoint_url: str = "http://localhost:9000"):
    return S3UploadUrlSigner(
        s3_client=create_s3_client(
            endpoint_url=endpoint_url,
            region="us-east-1",
            access_key_id="chave",
            secret_access_key="segredo",
        ),
        bucket="sura-arquivos",
        expires_in_seconds=expires_in_seconds,
        clock=lambda: SIGNED_AT,
    )


def test_UrlDePutNoBucketAssinaTipoETamanho() -> None:
    signed = _signer().sign_upload("file-1", "image/png", 1234)

    url = urlparse(signed.url)
    query = parse_qs(url.query)
    assert url.netloc == "localhost:9000"
    assert url.path == "/sura-arquivos/file-1"
    assert query["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    assert query["X-Amz-SignedHeaders"] == ["content-length;content-type;host"]
    assert query["X-Amz-Expires"] == ["600"]


def test_ValidadeComecaNaAssinatura() -> None:
    signed = _signer(expires_in_seconds=300).sign_upload("file-1", "image/png", 1)

    assert signed.expires_at == datetime(2026, 10, 10, 12, 5, tzinfo=UTC)


def test_TamanhosDiferentesGeramAssinaturasDiferentes() -> None:
    signer = _signer()

    first = parse_qs(urlparse(signer.sign_upload("file-1", "image/png", 1).url).query)
    second = parse_qs(urlparse(signer.sign_upload("file-1", "image/png", 2).url).query)

    assert first["X-Amz-Signature"] != second["X-Amz-Signature"]


def test_SemEndpointUsaOS3DaAws() -> None:
    url = urlparse(_signer(endpoint_url="").sign_upload("file-1", "image/png", 1).url)

    assert url.netloc.endswith("amazonaws.com")


def test_ValidadeDeveSerPositiva() -> None:
    with pytest.raises(ValueError):
        _signer(expires_in_seconds=0)
