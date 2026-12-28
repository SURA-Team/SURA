"""Clientes do diretorio e da estrutura com os campos da SPEC-023 (T019).

`chatPermissions` e `excludeChatPermission` no diretorio de Usuarios e `type` da
propriedade em `lookupPropertiesByIds`.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from chat_api.application.errors import DependencyUnavailableError
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller
from chat_api.infrastructure.clients.org_api_structure_lookup import (
    OrgApiStructureLookupClient,
)
from chat_api.infrastructure.clients.users_api_directory import UsersApiDirectoryClient


def _caller(dependency: str, handler: Callable[[httpx.Request], httpx.Response]) -> InternalHttpCaller:
    return InternalHttpCaller(
        dependency=dependency,
        client=httpx.Client(base_url="http://dep", transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
    )


def _page(items: list[dict[str, object]]) -> dict[str, object]:
    return {
        "success": True,
        "data": {
            "items": items,
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 1, "totalPages": 1},
        },
    }


def test_lista_envia_exclude_chat_permission_e_le_chat_permissions() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json=_page(
                [
                    {
                        "id": "u-1",
                        "status": "active",
                        "chatPermissions": ["chat.restrictedProfiles.contact"],
                    }
                ]
            ),
        )

    page = UsersApiDirectoryClient(_caller("users-api", handler)).list_active(
        search="ana",
        page=1,
        page_size=20,
        correlation_id="corr",
        exclude_chat_permission="chat.restrictedProfile.apply",
    )

    [request] = seen
    assert request.url.params["excludeChatPermission"] == "chat.restrictedProfile.apply"
    assert page.items[0].chat_permissions == ("chat.restrictedProfiles.contact",)


def test_lista_sem_exclusao_nao_envia_o_parametro() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_page([]))

    UsersApiDirectoryClient(_caller("users-api", handler)).list_active(
        search=None, page=1, page_size=20, correlation_id="corr"
    )

    assert "excludeChatPermission" not in seen[0].url.params


def test_chat_permissions_ausente_e_lista_vazia() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"success": True, "data": {"items": [{"id": "u-1", "status": "active"}]}}
        )

    [entry] = UsersApiDirectoryClient(_caller("users-api", handler)).lookup(["u-1"], "corr")

    assert entry.chat_permissions == ()


@pytest.mark.parametrize("value", ["chat.x.y", [1], {"a": 1}])
def test_chat_permissions_fora_do_formato_e_indisponibilidade(value: object) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        item = {"id": "u-1", "status": "active", "chatPermissions": value}
        return httpx.Response(200, json={"success": True, "data": {"items": [item]}})

    with pytest.raises(DependencyUnavailableError):
        UsersApiDirectoryClient(_caller("users-api", handler)).lookup(["u-1"], "corr")


def test_propriedade_traz_o_tipo_e_o_cargo_nao() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("properties/lookup"):
            item = {"id": "p-1", "name": "Sede", "status": "active", "type": "headquarters"}
        else:
            item = {"id": "j-1", "name": "Recepcionista", "status": "active"}
        return httpx.Response(200, json={"success": True, "data": {"items": [item]}})

    client = OrgApiStructureLookupClient(_caller("org-api", handler))

    [prop] = client.lookup_properties(["p-1"], "corr")
    [job] = client.lookup_job_titles(["j-1"], "corr")
    assert prop.type == "headquarters"
    assert job.type is None
