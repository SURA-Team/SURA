"""Cliente de listPropertyUserLinks do Servico de Usuarios (TASK-ORG-056, HLD geral 5.4)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.property_user_links import (
    PropertyUserLink,
    PropertyUserLinksUnavailableError,
)
from org_api.infrastructure.clients import CircuitBreaker, UsersApiLinkCountClient

Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler) -> UsersApiLinkCountClient:
    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        # O cache das contagens ligado nao pode alcancar os vinculos.
        cache_ttl_seconds=60.0,
    )


def _page(items: list[dict[str, object]], total_items: int | None = None) -> dict[str, object]:
    return {
        "success": True,
        "data": {
            "items": items,
            "pagination": {
                "page": 1,
                "pageSize": 20,
                "totalItems": len(items) if total_items is None else total_items,
                "totalPages": 1,
            },
        },
    }


def test_ConsultaOsVinculosComPaginacaoTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json=_page(
                [
                    {
                        "id": "user-1",
                        "name": "Adriana Almeida",
                        "email": "adriana@exemplo.com",
                        "sectorId": "sector-reception",
                        "jobTitleId": "job-title-receptionist",
                    },
                    {
                        "id": "user-2",
                        "email": "pendente@exemplo.com",
                        "sectorId": "sector-reception",
                        "jobTitleId": "job-title-receptionist",
                    },
                ]
            ),
        )

    links = _client(handler).user_links_for_request("token-usuario", "corr-1")
    result = links.list_links("property-1", 1, 20)

    assert result.items == (
        PropertyUserLink(
            user_id="user-1",
            email="adriana@exemplo.com",
            sector_id="sector-reception",
            job_title_id="job-title-receptionist",
            name="Adriana Almeida",
        ),
        PropertyUserLink(
            user_id="user-2",
            email="pendente@exemplo.com",
            sector_id="sector-reception",
            job_title_id="job-title-receptionist",
        ),
    )
    assert (result.page, result.page_size, result.total_items, result.total_pages) == (1, 20, 2, 1)
    [request] = seen
    assert request.url.path == "/api/v1/users/links"
    assert dict(request.url.params) == {"propertyId": "property-1", "page": "1", "pageSize": "20"}
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_VinculosNaoUsamOCacheDasContagens() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json=_page([]))

    links = _client(handler).user_links_for_request("token-usuario", None)
    links.list_links("property-1", 1, 20)
    links.list_links("property-1", 1, 20)

    assert len(calls) == 2


@pytest.mark.parametrize("status_code", [403, 503])
def test_RespostaDeErroTornaOsVinculosIndisponiveis(status_code: int) -> None:
    links = _client(lambda request: httpx.Response(status_code)).user_links_for_request(
        "token-usuario", None
    )

    with pytest.raises(PropertyUserLinksUnavailableError):
        links.list_links("property-1", 1, 20)


@pytest.mark.parametrize(
    "body",
    [
        {"success": True, "data": {"items": "x", "pagination": {}}},
        {"success": True, "data": {"items": [{"id": "user-1"}], "pagination": {}}},
        _page(
            [{"id": "user-1", "name": 7, "email": "a@b.c", "sectorId": "s", "jobTitleId": "j"}]
        ),
        _page([], total_items=-1),
    ],
)
def test_RespostaForaDoContratoEFalhaDoServico(body: object) -> None:
    links = _client(lambda request: httpx.Response(200, json=body)).user_links_for_request(
        "token-usuario", None
    )

    with pytest.raises(PropertyUserLinksUnavailableError):
        links.list_links("property-1", 1, 20)


def test_SetorEBuscaSoVaoQuandoInformados() -> None:
    """SPEC-009, research D5: `sectorId` e `search` repassados a `listPropertyUserLinks`."""

    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_page([]))

    links = _client(handler).user_links_for_request("token-usuario", "corr-1")
    links.list_links("property-1", 2, 10, sector_id="sector-reception", search="érica")
    links.list_links("property-1", 1, 20)

    assert list(seen[0].url.params.multi_items()) == [
        ("propertyId", "property-1"),
        ("page", "2"),
        ("pageSize", "10"),
        ("sectorId", "sector-reception"),
        ("search", "érica"),
    ]
    assert "sectorId" not in seen[1].url.params
    assert "search" not in seen[1].url.params
