"""Clientes do Servico de Arquivos dos anexos (SPEC-029): caminhos, `authorUserId`, o
token de quem pediu e a leitura das respostas do Contrato OpenAPI de Arquivos."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from chat_api.application.errors import DependencyUnavailableError
from chat_api.domain.attachment import FileStatus, ReadUrlOutcome
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.infrastructure.clients.files_api_link import FilesApiLinkClient
from chat_api.infrastructure.clients.files_api_summary import FilesApiSummaryClient
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

Handler = Callable[[httpx.Request], httpx.Response]


def _caller(handler: Handler) -> InternalHttpCaller:
    return InternalHttpCaller(
        dependency="files-api",
        client=httpx.Client(
            base_url="http://dep/api/v1/", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
    )


def test_resumo_le_o_arquivo_e_repassa_o_token() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {
                    "id": "f/1",
                    "name": "a.pdf",
                    "purpose": "chatAttachment",
                    "contentType": "application/pdf",
                    "sizeBytes": 10,
                    "status": "quarantined",
                    "uploadedById": "u-1",
                },
            },
        )

    summary = FilesApiSummaryClient(_caller(handler)).get_summary(
        "f/1", "corr", access_token="tok"
    )

    assert summary is not None
    assert (summary.status, summary.name, summary.uploaded_by_id) == (
        FileStatus.QUARANTINED,
        "a.pdf",
        "u-1",
    )
    [request] = seen
    assert request.url.raw_path.endswith(b"/files/f%2F1/summary")
    # Sem token de servico (local e test), o do usuario vai em `Authorization`.
    assert request.headers["Authorization"] == "Bearer tok"


def test_resumo_404_e_none_e_5xx_e_indisponivel() -> None:
    assert (
        FilesApiSummaryClient(_caller(lambda r: httpx.Response(404))).get_summary(
            "f", None
        )
        is None
    )
    with pytest.raises(DependencyUnavailableError):
        FilesApiSummaryClient(_caller(lambda r: httpx.Response(503))).get_summary(
            "f", None
        )


@pytest.mark.parametrize(
    ("status", "outcome"),
    [(409, ReadUrlOutcome.QUARANTINED), (404, ReadUrlOutcome.NOT_FOUND)],
)
def test_url_de_leitura_sem_conteudo(status: int, outcome: ReadUrlOutcome) -> None:
    result = FilesApiSummaryClient(_caller(lambda r: httpx.Response(status))).read_url(
        "f", None
    )
    assert result.outcome is outcome and result.url is None


def test_url_de_leitura_liberada() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"url": "https://s3/x", "expiresAt": "2026-12-19T12:15:00Z"},
            },
        )

    result = FilesApiSummaryClient(_caller(handler)).read_url("f", None)

    assert result.outcome is ReadUrlOutcome.RELEASED
    assert result.url == "https://s3/x"
    assert result.expires_at is not None and result.expires_at.tzinfo is not None


def test_vinculo_usa_put_com_o_autor_e_404_e_recusa() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(204 if request.url.path.endswith("/m-1") else 404)

    client = FilesApiLinkClient(_caller(handler))

    assert client.link("f-1", "m-1", "u-1", None, access_token="tok") is True
    assert client.link("f-1", "m-2", "u-1", None) is False
    first = seen[0]
    assert first.method == "PUT"
    assert first.url.path.endswith("/files/f-1/links/chatMessage/m-1")
    assert first.url.params["authorUserId"] == "u-1"
    assert first.headers["Authorization"] == "Bearer tok"


def test_desvinculo_usa_delete_e_aceita_404() -> None:
    methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        return httpx.Response(404)

    FilesApiLinkClient(_caller(handler)).unlink("f-1", "m-1", None)

    assert methods == ["DELETE"]
