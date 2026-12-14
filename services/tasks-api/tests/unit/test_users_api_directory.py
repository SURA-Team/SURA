"""Cliente do diretorio de Usuarios com `httpx.MockTransport` (SPEC-035, T055)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx
import pytest
from sura_common.service_auth import ServiceTokenProvider

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller
from tasks_api.infrastructure.clients.users_api_directory import UsersApiDirectoryClient

Handler = Callable[[httpx.Request], httpx.Response]
ENTRY = {
    "id": "u-2",
    "name": "Ana Souza",
    "status": "active",
    "photoFileId": "f-2",
    "propertyId": "p-1",
    "sectorId": "s-1",
    "jobTitleId": "j-1",
}


def _service_tokens() -> ServiceTokenProvider:
    def request_token(body: Any, correlation_id: str | None) -> Any:
        return {"data": {"serviceToken": "token-de-servico", "expiresIn": 900}}

    return ServiceTokenProvider(
        service_id="gerenciamento-de-tarefas",
        service_secret="segredo-de-teste-com-mais-de-32-caracteres",
        request_token=request_token,
    )


def _client(handler: Handler, *, with_token: bool = True) -> UsersApiDirectoryClient:
    return UsersApiDirectoryClient(
        InternalHttpCaller(
            dependency="users-api",
            client=httpx.Client(
                base_url="http://users.local/api/v1/", transport=httpx.MockTransport(handler)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            max_retries=0,
            service_tokens=_service_tokens() if with_token else None,
            audience="usuarios" if with_token else None,
        )
    )


def _page(items: list[Any]) -> dict[str, Any]:
    pagination = {"page": 1, "pageSize": 50, "totalItems": len(items), "totalPages": 1}
    return {"success": True, "data": {"items": items, "pagination": pagination}}


def test_list_by_property_envia_o_filtro_a_busca_e_o_token() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_page([ENTRY]))

    page = _client(handler).list_by_property(
        "p-1", search="ana", page=2, page_size=50, correlation_id="corr-1"
    )

    [request] = seen
    assert request.url.path == "/api/v1/users/directory"
    assert dict(request.url.params) == {
        "propertyId": "p-1",
        "page": "2",
        "pageSize": "50",
        "search": "ana",
    }
    assert request.headers["Authorization"] == "Bearer token-de-servico"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    [entry] = page.items
    assert (entry.id, entry.property_id, entry.sector_id, entry.job_title_id) == (
        "u-2",
        "p-1",
        "s-1",
        "j-1",
    )
    assert (page.total_items, page.total_pages) == (1, 1)


def test_list_by_property_sem_busca_nao_envia_search() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_page([]))

    _client(handler).list_by_property(
        "p-1", search=None, page=1, page_size=50, correlation_id=None
    )

    assert "search" not in seen[0].url.params


def test_lookup_envia_os_ids_sem_repetir_e_le_o_setor() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"success": True, "data": {"items": [ENTRY]}})

    [entry] = _client(handler).lookup(["u-1", "u-2", "u-1"], "corr-1")

    assert seen[0].url.path == "/api/v1/users/directory/lookup"
    assert seen[0].url.params.get_list("id") == ["u-1", "u-2"]
    assert entry.sector_id == "s-1"


def test_lookup_com_mais_de_100_ids_faz_varias_chamadas() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(len(request.url.params.get_list("id")))
        return httpx.Response(200, json={"success": True, "data": {"items": []}})

    _client(handler).lookup([f"u-{i}" for i in range(150)], None)

    assert calls == [100, 50]


def test_sem_provedor_nao_envia_token() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"success": True, "data": {"items": []}})

    _client(handler, with_token=False).lookup(["u-1"], None)

    assert "Authorization" not in seen[0].headers


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503),
        httpx.Response(403, json={"success": False}),
        httpx.Response(200, json={"success": True, "data": {"items": "x"}}),
        httpx.Response(200, json={"success": True, "data": {"items": [{"id": 1}]}}),
        httpx.Response(200, text="nao e json"),
    ],
    ids=["503", "403", "items-nao-lista", "item-invalido", "nao-json"],
)
def test_falha_ou_resposta_fora_do_contrato_vira_indisponibilidade(
    response: httpx.Response,
) -> None:
    client = _client(lambda request: response)

    with pytest.raises(DependencyUnavailableError):
        client.lookup(["u-1"], None)
    with pytest.raises(DependencyUnavailableError):
        client.list_by_property("p-1", search=None, page=1, page_size=50, correlation_id=None)


def test_falha_de_rede_vira_indisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede", request=request)

    with pytest.raises(DependencyUnavailableError):
        _client(handler).lookup(["u-1"], None)
