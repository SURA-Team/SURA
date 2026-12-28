"""Token de servico no vinculo da foto de perfil (ADR-031; TASK-USER-034).

Fora de `local` e `test`, o users-api leva o token de servico do destino `arquivos` em
`Authorization` e o do usuario em `X-Forwarded-Authorization`. Sem o token de servico, o
do usuario segue em `Authorization`, como antes.
"""

from __future__ import annotations

import httpx
import pytest

from users_api.api import self_registration
from users_api.api.internal_auth import USER_TOKEN_HEADER as ROUTE_USER_TOKEN_HEADER
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.files_api_profile_photo_links import (
    FilesApiProfilePhotoLinksClient,
)
from users_api.infrastructure.clients.service_token import (
    FILES_AUDIENCE,
    USER_TOKEN_HEADER,
)


class FakeProvider:
    def __init__(self) -> None:
        self.audiences: list[str] = []

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        self.audiences.append(audience)
        return f"token-{audience}"


def _client(requests: list[httpx.Request], service_token=None) -> FilesApiProfilePhotoLinksClient:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    return FilesApiProfilePhotoLinksClient(
        client=httpx.Client(
            base_url="http://files-api/api/v1/", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        service_token=service_token,
    )


def test_CabecalhoDoUsuarioEOMesmoDasRotasInternas() -> None:
    assert USER_TOKEN_HEADER == ROUTE_USER_TOKEN_HEADER
    assert FILES_AUDIENCE == "arquivos"


def test_ComTokenDeServicoOUsuarioVaiNoCabecalhoProprio() -> None:
    requests: list[httpx.Request] = []

    _client(requests, lambda: "token-servico").link("file-1", "user-1", "token-usuario", "c-1")

    assert requests[0].headers["Authorization"] == "Bearer token-servico"
    assert requests[0].headers[USER_TOKEN_HEADER] == "Bearer token-usuario"


@pytest.mark.parametrize("service_token", [None, lambda: None])
def test_SemTokenDeServicoOUsuarioSegueEmAuthorization(service_token) -> None:
    requests: list[httpx.Request] = []

    _client(requests, service_token).link("file-1", "user-1", "token-usuario", "c-1")

    assert requests[0].headers["Authorization"] == "Bearer token-usuario"
    assert USER_TOKEN_HEADER not in requests[0].headers


def test_DependenciaPedeOTokenDoDestinoArquivos(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = FakeProvider()
    monkeypatch.setattr(
        self_registration, "build_service_token_provider", lambda settings: provider
    )
    self_registration.get_files_api_links_client.cache_clear()
    requests: list[httpx.Request] = []
    try:
        client = self_registration.get_files_api_links_client()
        client._client = _client(requests)._client  # type: ignore[attr-defined]
        client.link("file-1", "user-1", "token-usuario", "c-1")
    finally:
        self_registration.get_files_api_links_client.cache_clear()

    assert provider.audiences == ["arquivos"]
    assert requests[0].headers["Authorization"] == "Bearer token-arquivos"
    assert requests[0].headers[USER_TOKEN_HEADER] == "Bearer token-usuario"
