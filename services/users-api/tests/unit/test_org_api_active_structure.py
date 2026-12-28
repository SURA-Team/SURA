"""Cliente de `getActiveStructureTree` (SPEC-019, T006; research D9)."""

from __future__ import annotations

import logging
from collections.abc import Callable

import httpx
import pytest

from users_api.application.ports.active_structure import StructureUnavailableError
from users_api.domain.structure_options import (
    ActiveJobTitle,
    ActiveProperty,
    ActiveSector,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_active_structure import (
    OrgApiActiveStructure,
)
from users_api.infrastructure.clients.service_token import ORG_AUDIENCE

Handler = Callable[[httpx.Request], httpx.Response]

TREE_BODY = {
    "success": True,
    "data": {
        "properties": [{"id": "p-1", "name": "Hotel Batel", "type": "hotel"}],
        "propertyTypeSectors": [
            {"type": "hotel", "sectorIds": ["s-rec"]},
            {"type": "headquarters", "sectorIds": []},
        ],
        "sectors": [{"id": "s-rec", "name": "Recepção", "jobTitleIds": ["c-rec"]}],
        "jobTitles": [
            {"id": "c-ger", "name": "Gerente", "parentJobTitleId": None},
            {"id": "c-rec", "name": "Recepcionista", "parentJobTitleId": "c-ger"},
        ],
    },
}


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    service_token: Callable[[], str | None] | None = None,
    logger: logging.Logger | None = None,
) -> OrgApiActiveStructure:
    return OrgApiActiveStructure(
        httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)),
        breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        max_retries=1,
        env="test",
        service_token=service_token,
        logger=logger,
    )


def test_ConvertePropriedadesSetoresECargos() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=TREE_BODY)

    tree = _client(handler, service_token=lambda: "token-servico").active_structure("corr-1")

    assert tree.properties == (ActiveProperty("p-1", "Hotel Batel", "hotel"),)
    assert tree.property_type_sectors == {"hotel": ("s-rec",), "headquarters": ()}
    assert tree.sectors == (ActiveSector("s-rec", "Recepção", ("c-rec",)),)
    assert tree.job_titles == (
        ActiveJobTitle("c-ger", "Gerente", None),
        ActiveJobTitle("c-rec", "Recepcionista", "c-ger"),
    )
    [request] = seen
    assert request.url.path == "/api/v1/structure-tree"
    assert request.url.params.multi_items() == []
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert request.headers["Authorization"] == "Bearer token-servico"


def test_DestinoDoTokenEEstruturaOrganizacional() -> None:
    assert ORG_AUDIENCE == "estrutura-organizacional"


def test_SemTokenNaoEnviaAuthorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=TREE_BODY)

    _client(handler).active_structure(None)

    assert "Authorization" not in seen[0].headers
    assert "X-Correlation-ID" not in seen[0].headers


@pytest.mark.parametrize("status", [400, 401, 403, 500, 503])
def test_RespostaDeErroViraIndisponibilidade(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"success": False})

    with pytest.raises(StructureUnavailableError):
        _client(handler).active_structure("corr-1")


def test_5xxTemUmaRetentativa() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503) if len(calls) == 1 else httpx.Response(200, json=TREE_BODY)

    assert len(_client(handler).active_structure("corr-1").properties) == 1
    assert len(calls) == 2


@pytest.mark.parametrize(
    "error", [httpx.ConnectError("sem rede"), httpx.ReadTimeout("tempo esgotado")]
)
def test_FalhaDeRedeOuTimeoutViraIndisponibilidadeDepoisDaRetentativa(
    error: httpx.TransportError,
) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise error

    with pytest.raises(StructureUnavailableError):
        _client(handler).active_structure("corr-1")

    assert len(calls) == 2


@pytest.mark.parametrize(
    "body",
    [
        {"success": True, "data": {}},
        {"success": True, "data": {**TREE_BODY["data"], "properties": [{"id": 1, "name": "X", "type": "hotel"}]}},
        {"success": True, "data": {**TREE_BODY["data"], "sectors": "x"}},
    ],
)
def test_FormatoInvalidoViraIndisponibilidade(body: dict) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=body)

    with pytest.raises(StructureUnavailableError):
        _client(handler).active_structure("corr-1")


def test_CircuitoAbertoNaoChamaOServico() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = _client(handler, breaker)
    with pytest.raises(StructureUnavailableError):
        client.active_structure("corr-1")
    with pytest.raises(StructureUnavailableError):
        client.active_structure("corr-1")

    assert len(calls) == 2  # a primeira chamada e a retentativa; a segunda, barrada


def test_LogDeFalhaEJsonSemOToken() -> None:
    logger = logging.getLogger("teste-org-api-active-structure")
    logger.setLevel(logging.WARNING)
    capture = _Capture()
    logger.addHandler(capture)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403)

    with pytest.raises(StructureUnavailableError):
        _client(handler, service_token=lambda: "token-secreto", logger=logger).active_structure(
            "corr-1"
        )

    [message] = capture.messages
    assert '"statusCode": 403' in message
    assert '"correlationId": "corr-1"' in message
    assert "token-secreto" not in message
