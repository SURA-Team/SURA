"""Token de servico nas chamadas ao Servico de Usuarios (ADR-031; SPEC-010, D11 e T014)."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator

import httpx
import pytest

from org_api.api import dependencies
from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.property_job_titles import (
    PropertyJobTitlesUnavailableError,
)
from org_api.application.ports.property_user_links import (
    PropertyUserLinksUnavailableError,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.structure_link_counter import (
    StructureLinkCountUnavailableError,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiLinkCountClient,
    UsersApiStructureLinkCounter,
)
from org_api.infrastructure.clients.service_token import (
    USERS_AUDIENCE,
    build_service_token_provider,
    service_token_for,
)
from org_api.settings import OrgSettings

USER_TOKEN = "token-usuario"
# A resposta simulada e sempre um erro: so os cabecalhos importam.
UNAVAILABLE = (
    CollaboratorCountUnavailableError,
    PropertyJobTitlesUnavailableError,
    PropertyUserLinksUnavailableError,
    SectorLinkCountUnavailableError,
    StructureLinkCountUnavailableError,
)
TokenSource = Callable[[], str | None] | None


def _client(requests: list[httpx.Request], token: TokenSource) -> UsersApiLinkCountClient:
    """Cliente cujo transporte guarda a requisicao e responde erro."""

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(404)

    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
        service_token=token,
    )


CALLS: dict[str, Callable[[UsersApiLinkCountClient], object]] = {
    "link-counts": lambda client: client.count(["p-1"], USER_TOKEN, "c-1"),
    "link-counts-sem-cache": lambda client: client.count_property_links(
        ["p-1"], USER_TOKEN, "c-1"
    ),
    "sector-link-counts": lambda client: client.sector_counter_for_request(
        USER_TOKEN, "c-1"
    ).count(["s-1"], ["p-1"]),
    "vinculos": lambda client: client.user_links_for_request(USER_TOKEN, "c-1").list_links(
        "p-1", 1, 20
    ),
    "job-titles": lambda client: client.job_titles_for_request(
        USER_TOKEN, "c-1"
    ).job_title_ids_by_property(["p-1"]),
    "structure-link-counts": lambda client: UsersApiStructureLinkCounter(
        client, USER_TOKEN, "c-1"
    ).count_sector("s-1"),
}


@pytest.fixture(params=list(CALLS.values()), ids=list(CALLS))
def call(request: pytest.FixtureRequest) -> Callable[[UsersApiLinkCountClient], object]:
    return request.param


def test_OTokenDeServicoVaiEmAuthorizationEODoUsuarioEmHeaderProprio(
    call: Callable[[UsersApiLinkCountClient], object],
) -> None:
    requests: list[httpx.Request] = []

    with pytest.raises(UNAVAILABLE):
        call(_client(requests, lambda: "token-servico"))

    [request] = requests
    assert request.headers["Authorization"] == "Bearer token-servico"
    assert request.headers["X-Forwarded-Authorization"] == f"Bearer {USER_TOKEN}"
    assert request.headers["X-Correlation-ID"] == "c-1"


@pytest.mark.parametrize("token", [None, lambda: None], ids=["sem-segredo", "sem-token-da-auth"])
def test_SemTokenDeServicoOTokenDoUsuarioSegueEmAuthorization(
    call: Callable[[UsersApiLinkCountClient], object], token: TokenSource
) -> None:
    requests: list[httpx.Request] = []

    with pytest.raises(UNAVAILABLE):
        call(_client(requests, token))

    [request] = requests
    assert request.headers["Authorization"] == f"Bearer {USER_TOKEN}"
    assert "X-Forwarded-Authorization" not in request.headers


def test_OTokenEPedidoAAuthApiComOIdentificadorEODestinoDoContrato() -> None:
    bodies: list[dict[str, str]] = []

    def auth(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"serviceToken": "token-servico", "expiresIn": 300},
            },
        )

    provider = build_service_token_provider(
        OrgSettings(service_client_secret="segredo-de-teste"), httpx.MockTransport(auth)
    )
    token = service_token_for(provider, USERS_AUDIENCE)

    assert token is not None
    assert (token(), token()) == ("token-servico", "token-servico")
    # O provedor guarda o token: so uma chamada a Auth API.
    [body] = bodies
    assert body["audience"] == "usuarios"
    assert "estrutura-organizacional" in body.values()
    assert "segredo-de-teste" in body.values()


def test_SemSegredoNaoHaProvedor() -> None:
    assert build_service_token_provider(OrgSettings()) is None
    assert service_token_for(None, USERS_AUDIENCE) is None


def test_AuthApiForaDoArDeixaAChamadaSemTokenDeServico() -> None:
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora do ar", request=request)

    provider = build_service_token_provider(
        OrgSettings(service_client_secret="segredo-de-teste"), httpx.MockTransport(down)
    )
    token = service_token_for(provider, USERS_AUDIENCE)

    assert token is not None
    assert token() is None


class _FakeProvider:
    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        del correlation_id
        return f"token-{audience}"


@pytest.fixture
def with_provider(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    factories = (
        dependencies.get_service_token_provider,
        dependencies.get_users_api_client,
        dependencies.get_invitation_cancellation_client,
    )
    monkeypatch.setattr(
        dependencies, "build_service_token_provider", lambda settings: _FakeProvider()
    )
    for factory in factories:
        factory.cache_clear()
    yield
    for factory in factories:
        factory.cache_clear()


def test_ALigacaoDoServicoUsaOTokenComODestinoUsuarios(with_provider: None) -> None:
    del with_provider

    token = dependencies.get_users_api_client()._service_token

    assert token is not None
    assert token() == "token-usuarios"


def test_OCancelamentoDeConvitesUsaOTokenEOTimeoutProprio(with_provider: None) -> None:
    """SPEC-010, D10 e D11: so a resposta tem o timeout longo, com a transacao aberta (D18)."""

    del with_provider

    client = dependencies.get_invitation_cancellation_client()

    assert client._service_token is not None
    assert client._service_token() == "token-usuarios"
    timeout = client._client.timeout
    assert (timeout.connect, timeout.pool, timeout.read) == (2.0, 2.0, 15.0)
    assert client._circuit_breaker is not dependencies.get_users_api_circuit_breaker()
