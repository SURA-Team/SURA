"""Cliente de getUserOfficialLink do Servico de Usuarios (SPEC-020, pesquisa D1, HLD 5.4)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.official_link import (
    OfficialLink,
    OfficialLinkUnavailableError,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiOfficialLinkClient,
    UsersApiOfficialLinkReader,
)

Handler = Callable[[httpx.Request], httpx.Response]

LINK = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-1"}


def _reader(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    correlation_id: str | None = "corr-1",
) -> UsersApiOfficialLinkReader:
    client = UsersApiOfficialLinkClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
    )
    return client.for_request(correlation_id)


def _ok(data: dict[str, object]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def test_ConsultaOVinculoSemTokenEComCorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"id": "user-1", "officialLink": LINK})

    link = _reader(handler).official_link("user-1")

    assert link == OfficialLink("property-1", "sector-reception", "jt-1")
    [request] = seen
    assert request.method == "GET"
    assert request.url.path == "/api/v1/users/user-1/official-link"
    assert "Authorization" not in request.headers
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_VinculoEConsultadoUmaVezPorRequisicao() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return _ok({"id": request.url.path.split("/")[-2], "officialLink": LINK})

    reader = _reader(handler)

    assert reader.official_link("user-1") == reader.official_link("user-1")
    reader.official_link("user-2")
    assert len(calls) == 2


def test_SemOfficialLinkDevolveNone() -> None:
    assert _reader(lambda _: _ok({"id": "user-1"})).official_link("user-1") is None


def test_UsuarioInexistenteDevolveNone() -> None:
    # O usuario do token nao existe: sem vinculo, e a operacao responde 403 (FR-011).
    response = httpx.Response(404, json={"success": False, "error": {"code": "USER_NOT_FOUND"}})

    assert _reader(lambda _: response).official_link("user-1") is None


def test_IdentificadorComCaracteresEspeciaisVaiCodificado() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"id": "a/b", "officialLink": LINK})

    _reader(handler).official_link("a/b")

    assert seen[0].url.raw_path == b"/api/v1/users/a%2Fb/official-link"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(503),
        httpx.Response(403, json={"success": False}),
        httpx.Response(200, json={"success": True}),
        _ok({"id": "outro", "officialLink": LINK}),
        _ok({"id": "user-1", "officialLink": {"propertyId": "", "sectorId": "s", "jobTitleId": "j"}}),
        httpx.Response(200, text="nao e json"),
    ],
)
def test_FalhaOuRespostaInvalidaViraIndisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(OfficialLinkUnavailableError):
        _reader(lambda _: response).official_link("user-1")


def test_RetentaUmaVezNoErroDeServidor() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(503)
        return _ok({"id": "user-1", "officialLink": LINK})

    assert _reader(handler).official_link("user-1") is not None
    assert len(calls) == 2


def test_FalhaDeRedeViraIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede", request=request)

    with pytest.raises(OfficialLinkUnavailableError):
        _reader(handler).official_link("user-1")


def test_CircuitoAbertoNaoChamaOServico() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    reader = _reader(handler, breaker)
    with pytest.raises(OfficialLinkUnavailableError):
        reader.official_link("user-1")
    calls.clear()

    with pytest.raises(OfficialLinkUnavailableError):
        reader.official_link("user-1")
    assert calls == []
