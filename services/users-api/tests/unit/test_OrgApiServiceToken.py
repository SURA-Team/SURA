"""Token de servico nas chamadas do users-api a Estrutura Organizacional (ADR-031).

Revisao do Tech Lead de 2026-12-09 no #150: com a T086 da SPEC-022, o users-api ja obtem o
token de servico, e as chamadas dos responsaveis de propriedade (SPEC-013) passam a leva-lo
em `Authorization`, com o destino `estrutura-organizacional`.
"""

from __future__ import annotations

import httpx
import pytest
from sura_common.service_auth import ServiceTokenUnavailableError

from users_api.api import dependencies
from users_api.domain.property_managers import ManagerChangeKind, PropertyManagerChange
from users_api.infrastructure.clients.service_token import (
    ORG_AUDIENCE,
    service_token_for,
)


class FakeProvider:
    def __init__(self, error: Exception | None = None) -> None:
        self.audiences: list[str] = []
        self._error = error

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        self.audiences.append(audience)
        if self._error is not None:
            raise self._error
        return f"token-{audience}"


def test_SemProvedorOClienteChamaSemToken() -> None:
    assert service_token_for(None, ORG_AUDIENCE) is None


def test_TokenDoDestinoEstruturaOrganizacional() -> None:
    provider = FakeProvider()

    token = service_token_for(provider, ORG_AUDIENCE)  # type: ignore[arg-type]

    assert token is not None
    assert token() == "token-estrutura-organizacional"
    assert provider.audiences == ["estrutura-organizacional"]


def test_SemOTokenDaAuthApiAChamadaSegueSemEle() -> None:
    token = service_token_for(FakeProvider(ServiceTokenUnavailableError()), ORG_AUDIENCE)  # type: ignore[arg-type]

    assert token is not None
    assert token() is None


@pytest.fixture
def with_provider(monkeypatch: pytest.MonkeyPatch):
    provider = FakeProvider()
    monkeypatch.setattr(dependencies, "build_service_token_provider", lambda settings: provider)
    dependencies.get_property_managers.cache_clear()
    dependencies.get_structure_names.cache_clear()
    yield provider
    dependencies.get_property_managers.cache_clear()
    dependencies.get_structure_names.cache_clear()


def test_ResponsaveisDePropriedadeLevamOTokenEmAuthorization(with_provider: FakeProvider) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        data = {"userId": "user-10", "kind": "inactivation", "effects": [], "warnings": []}
        return httpx.Response(200, json={"success": True, "data": data})

    managers = dependencies.get_property_managers()
    managers._client = httpx.Client(  # type: ignore[attr-defined]
        base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)
    )
    change = PropertyManagerChange(
        user_id="user-10", kind=ManagerChangeKind.INACTIVATION, requested_by="user-1"
    )

    managers.check(change, "corr-1")

    assert requests[0].headers["Authorization"] == "Bearer token-estrutura-organizacional"


def test_NomesDaEstruturaLevamOToken(with_provider: FakeProvider) -> None:
    names = dependencies.get_structure_names()

    assert names._service_token is not None  # type: ignore[attr-defined]
    assert names._service_token() == "token-estrutura-organizacional"  # type: ignore[attr-defined]
