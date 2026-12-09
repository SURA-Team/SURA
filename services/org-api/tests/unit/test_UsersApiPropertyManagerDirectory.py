"""Cliente de listPropertyManagerCandidates do Servico de Usuarios (TASK-ORG-020, HLD 5.4)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx
import pytest

from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiPropertyManagerClient,
    UsersApiPropertyManagerDirectory,
)

Handler = Callable[[httpx.Request], httpx.Response]

ANA = {"id": "user-10", "name": "Ana Prado", "phone": "41999990001", "email": "ana@exemplo.com"}
BRUNO = {"id": "user-11", "name": "Bruno Lima"}


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    base_url: str = "http://users-api/api/v1",
) -> UsersApiPropertyManagerClient:
    return UsersApiPropertyManagerClient(
        client=httpx.Client(base_url=base_url, transport=httpx.MockTransport(handler)),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
    )


def _directory(
    client: UsersApiPropertyManagerClient,
    correlation_id: str | None = "corr-1",
) -> UsersApiPropertyManagerDirectory:
    return client.for_request(correlation_id)


def _ok(*items: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"items": list(items)}})


def test_RepassaQueryELimitSemTokenEComCorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(ANA, BRUNO)

    managers = _directory(_client(handler)).search("ana", 3)

    assert list(managers) == [
        PropertyManager("user-10", "Ana Prado", "41999990001", "ana@exemplo.com"),
        PropertyManager("user-11", "Bruno Lima"),
    ]
    [request] = seen
    assert request.method == "GET"
    assert request.url.path == "/api/v1/users/property-manager-candidates"
    assert request.url.params.multi_items() == [("query", "ana"), ("limit", "3")]
    assert "Authorization" not in request.headers
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_SemQueryEnviaSoOLimit() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok()

    assert list(_directory(_client(handler), correlation_id=None).search(None, 8)) == []
    [request] = seen
    assert request.url.params.multi_items() == [("limit", "8")]
    assert "X-Correlation-ID" not in request.headers


def test_BaseSemPrefixoChamaARotaDoMock() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        return _ok()

    _directory(_client(handler, base_url="http://toxiproxy:8667")).search(None, 8)

    assert seen == ["/users/property-manager-candidates"]


def test_RepeteUmaVezDepoisDeFalhaDeRede() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ConnectError("queda", request=request)
        return _ok(BRUNO)

    assert [m.id for m in _directory(_client(handler)).search(None, 8)] == ["user-11"]
    assert len(attempts) == 2


def test_TimeoutNasDuasTentativasTornaABuscaIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ReadTimeout("lento", request=request)

    with pytest.raises(PropertyManagerDirectoryUnavailableError):
        _directory(_client(handler)).search("ana", 8)
    assert len(attempts) == 2


def test_Erro5xxERepetidoUmaVezEDepoisFicaIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(503)

    with pytest.raises(PropertyManagerDirectoryUnavailableError):
        _directory(_client(handler)).search(None, 8)
    assert len(attempts) == 2


def test_Recusa4xxNaoERepetidaEFicaIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(400, json={"success": False})

    with pytest.raises(PropertyManagerDirectoryUnavailableError):
        _directory(_client(handler)).search(None, 8)
    assert len(attempts) == 1


@pytest.mark.parametrize(
    "body",
    [
        {"success": True},
        {"success": True, "data": {"items": "nao-lista"}},
        {"success": True, "data": {"items": [{"id": "user-1"}]}},
        {"success": True, "data": {"items": [{"id": "", "name": "Sem id"}]}},
        {"success": True, "data": {"items": [{"id": "user-1", "name": 10}]}},
        {"success": True, "data": {"items": [{"id": "user-1", "name": "Ana", "email": 5}]}},
        {"success": True, "data": {"items": ["user-1"]}},
    ],
)
def test_RespostaForaDoContratoTornaABuscaIndisponivel(body: dict[str, Any]) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=body)

    with pytest.raises(PropertyManagerDirectoryUnavailableError):
        _directory(_client(handler)).search(None, 8)


def test_CircuitoAbertoNaoChamaOServico() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ConnectError("fora do ar", request=request)

    client = _client(handler, breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30))
    directory = _directory(client)
    for _ in range(2):
        with pytest.raises(PropertyManagerDirectoryUnavailableError):
            directory.search(None, 8)
    calls_before = len(attempts)

    with pytest.raises(PropertyManagerDirectoryUnavailableError):
        directory.search(None, 8)

    assert len(attempts) == calls_before


def test_LePropriedadeECargoDoVinculoDoCandidato() -> None:
    # SPEC-013, research D10: opcionais, ausentes sem vinculo.
    linked = {**BRUNO, "propertyId": "property-1", "jobTitleId": "jt-gerente"}

    def handler(request: httpx.Request) -> httpx.Response:
        return _ok(ANA, linked)

    ana, bruno = _directory(_client(handler)).search(None, 8)

    assert (ana.property_id, ana.job_title_id) == (None, None)
    assert (bruno.property_id, bruno.job_title_id) == ("property-1", "jt-gerente")
