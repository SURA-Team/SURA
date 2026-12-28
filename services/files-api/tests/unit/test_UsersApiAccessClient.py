"""Cliente de Usuarios do acesso as pastas (SPEC-002, T010; ADR-031 e ADR-007)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest
from sura_common.service_auth import ServiceTokenUnavailableError

from files_api.application.ports.user_access_directory import (
    DirectoryUnavailableError,
    OfficialLink,
    RoleEntry,
)
from files_api.infrastructure.clients import CircuitBreaker
from files_api.infrastructure.clients.internal_http import InternalHttpCaller
from files_api.infrastructure.clients.users_api_access import UsersApiAccessClient

Handler = Callable[[httpx.Request], httpx.Response]


class FakeTokens:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.audiences: list[str] = []
        self.invalidated: list[str] = []

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        if self.fail:
            raise ServiceTokenUnavailableError(status_code=503)
        self.audiences.append(audience)
        return "token-servico"

    def invalidate(self, audience: str) -> None:
        self.invalidated.append(audience)


def _client(
    handler: Handler,
    tokens: FakeTokens | None = None,
    breaker: CircuitBreaker | None = None,
) -> UsersApiAccessClient:
    caller = InternalHttpCaller(
        "users-api",
        httpx.Client(base_url="http://users/api/v1/", transport=httpx.MockTransport(handler)),
        breaker or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
        service_tokens=tokens or FakeTokens(),  # type: ignore[arg-type]
        audience="usuarios",
    )
    return UsersApiAccessClient(caller)


def _ok(data: object) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def test_LeSoOsPerfisComTokenDeServicoECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"userId": "u-1", "roles": ["auditoria", "gerente"], "permissions": []})

    tokens = FakeTokens()
    roles = _client(handler, tokens).get_roles("u-1", "corr-1")

    assert roles == frozenset({"auditoria", "gerente"})
    assert seen[0].url.path == "/api/v1/users/u-1/authorization"
    assert seen[0].headers["Authorization"] == "Bearer token-servico"
    assert seen[0].headers["X-Correlation-ID"] == "corr-1"
    assert tokens.audiences == ["usuarios"]


def test_UsuarioDesconhecidoNaoTemPerfilNemVinculo() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"success": False, "error": {"code": "USER_NOT_FOUND"}})

    client = _client(handler)

    assert client.get_roles("u-x", None) == frozenset()
    assert client.get_official_link("u-x", None) is None


def test_VinculoOficialComESemSetor() -> None:
    links = iter(
        [
            {"id": "u-1", "officialLink": {"propertyId": "p-1", "sectorId": "s-1", "jobTitleId": "j"}},
            {"id": "u-2", "officialLink": {"propertyId": "p-2", "jobTitleId": "j"}},
            {"id": "u-3"},
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return _ok(next(links))

    client = _client(handler)

    assert client.get_official_link("u-1", None) == OfficialLink("p-1", "s-1")
    assert client.get_official_link("u-2", None) == OfficialLink("p-2", None)
    assert client.get_official_link("u-3", None) is None


def test_ListaDePerfisSemOAdminOrdenadaPeloNome() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/roles/directory"
        return _ok(
            {
                "items": [
                    {"code": "gerente", "name": "Gerente de hotel"},
                    {"code": "admin", "name": "Administrador"},
                    {"code": "auditoria", "name": "Auditoria"},
                ]
            }
        )

    assert _client(handler).list_roles(None) == (
        RoleEntry("auditoria", "Auditoria"),
        RoleEntry("gerente", "Gerente de hotel"),
    )


def test_NomesEmLotesDeCemSemRepetir() -> None:
    batches: list[list[str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params.get_list("id")
        batches.append(ids)
        return _ok({"items": [{"id": item, "name": f"Pessoa {item}", "managerCandidate": False} for item in ids]})

    ids = [f"u-{index}" for index in range(150)] + ["u-1"]
    names = _client(handler).lookup_users(ids, None)

    assert [len(batch) for batch in batches] == [100, 50]
    assert names["u-149"] == "Pessoa u-149"


def test_RetentaUmaVezNoErroDoServidor() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(503)
        return _ok({"userId": "u-1", "roles": [], "permissions": []})

    assert _client(handler).get_roles("u-1", None) == frozenset()
    assert len(calls) == 2


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(200, json={"success": True, "data": {"roles": "admin"}}),
        httpx.Response(200, text="nao e json"),
    ],
)
def test_FalhaOuRespostaForaDoContratoViraIndisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(DirectoryUnavailableError):
        _client(lambda request: response).get_roles("u-1", None)


def test_ErroDeRedeViraIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout", request=request)

    with pytest.raises(DirectoryUnavailableError):
        _client(handler).get_roles("u-1", None)


def test_CircuitoAbertoNaoChamaOServico() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = _client(handler, breaker=CircuitBreaker(failure_threshold=1, reset_timeout_seconds=60))
    with pytest.raises(DirectoryUnavailableError):
        client.get_roles("u-1", None)
    with pytest.raises(DirectoryUnavailableError):
        client.get_roles("u-1", None)

    assert len(calls) == 2  # so a primeira chamada, com a retentativa


def test_SemTokenDeServicoNaoChamaENega() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return _ok({"roles": []})

    with pytest.raises(DirectoryUnavailableError):
        _client(handler, FakeTokens(fail=True)).get_roles("u-1", None)
    assert calls == []


def test_TokenRecusadoSaiDoCache() -> None:
    tokens = FakeTokens()
    with pytest.raises(DirectoryUnavailableError):
        _client(lambda request: httpx.Response(401), tokens).list_roles(None)
    assert tokens.invalidated == ["usuarios"]
