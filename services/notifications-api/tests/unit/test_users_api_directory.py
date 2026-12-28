"""Cliente de `lookupUserDirectory` (SPEC-040, T023; D4, passo 2, e D5).

Lotes de 100 identificadores, nome e situacao de cada um, e a falha como erro de
dependencia: com Usuarios fora, o despacho devolve o evento a espera.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from notifications_api.application.errors import DependencyUnavailableError
from notifications_api.application.ports.user_directory import DirectoryEntry
from notifications_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from notifications_api.infrastructure.clients.internal_http import InternalHttpCaller
from notifications_api.infrastructure.clients.users_api_directory import (
    LOOKUP_PATH,
    UsersApiDirectoryClient,
)


def _client(handler: Any, max_retries: int = 0) -> UsersApiDirectoryClient:
    return UsersApiDirectoryClient(
        InternalHttpCaller(
            dependency="users-api",
            client=httpx.Client(
                base_url="http://users/api/v1/", transport=httpx.MockTransport(handler)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            max_retries=max_retries,
        )
    )


def _item(user_id: str, status: str = "active", name: str | None = None) -> dict[str, Any]:
    return {
        "id": user_id,
        "name": name,
        "status": status,
        "photoFileId": None,
        "propertyId": "p-1",
        "sectorId": None,
        "jobTitleId": None,
    }


def test_devolve_nome_e_situacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"items": [_item("u-1", name="Ana"), _item("u-2", "inactive")]},
            },
        )

    entries = _client(handler).lookup(["u-1", "u-2", "u-3"], "corr-1")

    assert entries == [
        DirectoryEntry("u-1", "active", "Ana"),
        DirectoryEntry("u-2", "inactive", None),
    ]
    assert not entries[0].inactive
    assert entries[1].inactive
    assert seen[0].url.path == f"/api/v1/{LOOKUP_PATH}"
    assert seen[0].url.params.get_list("id") == ["u-1", "u-2", "u-3"]
    assert seen[0].headers["X-Correlation-ID"] == "corr-1"


@pytest.mark.parametrize("status", ["active", "pending", "transferred", "blocked"])
def test_so_inactive_deixa_de_receber(status: str) -> None:
    assert not DirectoryEntry("u", status).inactive


def test_divide_em_lotes_de_100_sem_repetir() -> None:
    batches: list[list[str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params.get_list("id")
        batches.append(ids)
        return httpx.Response(200, json={"data": {"items": [_item(i) for i in ids]}})

    ids = [f"u-{n}" for n in range(250)]
    entries = _client(handler).lookup([*ids, "u-0"], None)

    assert [len(batch) for batch in batches] == [100, 100, 50]
    assert [entry.id for entry in entries] == ids


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, json={}),
        httpx.Response(403, json={}),
        httpx.Response(200, json={"data": {}}),
        httpx.Response(200, json={"data": {"items": [{"id": 1, "status": "active"}]}}),
        httpx.Response(200, content=b"nao e json"),
    ],
    ids=["500", "403", "sem-items", "id-invalido", "corpo-invalido"],
)
def test_falha_vira_erro_de_dependencia(response: httpx.Response) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return response

    with pytest.raises(DependencyUnavailableError) as exc_info:
        _client(handler).lookup(["u-1"], None)

    assert exc_info.value.dependency == "users-api"


def test_falha_de_rede_vira_erro_de_dependencia() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora", request=request)

    with pytest.raises(DependencyUnavailableError):
        _client(handler, max_retries=1).lookup(["u-1"], None)
