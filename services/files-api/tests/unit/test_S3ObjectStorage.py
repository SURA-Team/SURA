"""Acesso aos objetos do bucket, com as chamadas ao S3 simuladas pelo Stubber."""

from __future__ import annotations

import io
from collections.abc import Iterator

import pytest
from botocore.response import StreamingBody
from botocore.stub import Stubber

from files_api.infrastructure.storage import S3ObjectStorage, create_s3_client

BUCKET = "sura-arquivos"


@pytest.fixture
def stubbed() -> Iterator[tuple[S3ObjectStorage, Stubber]]:
    client = create_s3_client(
        endpoint_url="http://localhost:9000",
        region="us-east-1",
        access_key_id="chave",
        secret_access_key="segredo",
    )
    with Stubber(client) as stubber:
        yield S3ObjectStorage(client, BUCKET), stubber
        stubber.assert_no_pending_responses()


def test_LeOConteudoDoObjeto(stubbed) -> None:
    storage, stubber = stubbed
    stubber.add_response(
        "get_object",
        {"Body": StreamingBody(io.BytesIO(b"conteudo"), len(b"conteudo"))},
        {"Bucket": BUCKET, "Key": "file-1"},
    )

    assert storage.read("file-1") == b"conteudo"


@pytest.mark.parametrize("code", ["NoSuchKey", "404"])
def test_ObjetoInexistenteVoltaComoNone(stubbed, code: str) -> None:
    storage, stubber = stubbed
    stubber.add_client_error("get_object", service_error_code=code, http_status_code=404)

    assert storage.read("file-1") is None


def test_OutroErroDeLeituraNaoEEscondido(stubbed) -> None:
    storage, stubber = stubbed
    stubber.add_client_error("get_object", service_error_code="AccessDenied", http_status_code=403)

    with pytest.raises(Exception, match="AccessDenied"):
        storage.read("file-1")


def test_GravaComOTipoInformado(stubbed) -> None:
    storage, stubber = stubbed
    stubber.add_response(
        "put_object",
        {},
        {"Bucket": BUCKET, "Key": "file-1", "Body": b"jpeg", "ContentType": "image/jpeg"},
    )

    storage.write("file-1", b"jpeg", "image/jpeg")


def test_RemoveOObjeto(stubbed) -> None:
    storage, stubber = stubbed
    stubber.add_response("delete_object", {}, {"Bucket": BUCKET, "Key": "file-1"})

    storage.delete("file-1")


def test_ExisteConsultaSoOCabecalhoDoObjeto(stubbed) -> None:
    storage, stubber = stubbed
    stubber.add_response("head_object", {"ContentLength": 8}, {"Bucket": BUCKET, "Key": "file-1"})

    assert storage.exists("file-1") is True


@pytest.mark.parametrize("code", ["NoSuchKey", "404", "NotFound"])
def test_ObjetoInexistenteNaoExiste(stubbed, code: str) -> None:
    storage, stubber = stubbed
    stubber.add_client_error("head_object", service_error_code=code, http_status_code=404)

    assert storage.exists("file-1") is False


def test_OutroErroDaConsultaDeExistenciaNaoEEscondido(stubbed) -> None:
    storage, stubber = stubbed
    stubber.add_client_error("head_object", service_error_code="AccessDenied", http_status_code=403)

    with pytest.raises(Exception, match="AccessDenied"):
        storage.exists("file-1")
