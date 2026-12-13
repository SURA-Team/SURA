"""Token de servico do org-api nas rotas internas dos outros servicos (ADR-031; TASK-USER-034).

Fora de `local` e `test`, o org-api pede o token a Auth API e o envia em `Authorization`;
o token do usuario, quando ha, vai em `X-Forwarded-Authorization`. Sem o token, a chamada
continua como antes: o token do usuario em `Authorization`.
"""

from __future__ import annotations

import json

import httpx
import pytest
from sura_common.service_auth import SERVICE_TOKEN_PATH, ServiceTokenUnavailableError

from org_api.api import dependencies
from org_api.api.internal_auth import SERVICE_IDENTIFIER
from org_api.infrastructure.clients.service_token import (
    FILES_AUDIENCE,
    SERVICE_ID,
    USER_TOKEN_HEADER,
    build_service_token_provider,
    internal_call_headers,
    service_token_for,
)
from org_api.settings import OrgSettings, load_org_settings

READ_URL = "https://s3.example/foto.jpg?assinatura"


class FakeProvider:
    def __init__(self, error: Exception | None = None) -> None:
        self.audiences: list[str] = []
        self._error = error

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        self.audiences.append(audience)
        if self._error is not None:
            raise self._error
        return f"token-{audience}"


def test_IdentificadorDoChamadorEOMesmoDasRotasInternasDoOrgApi() -> None:
    assert SERVICE_ID == SERVICE_IDENTIFIER


@pytest.mark.parametrize("env", ["development", "production"])
def test_SegredoEObrigatorioForaDeLocalETest(env: str) -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET"):
        load_org_settings({"SURA_ENV": env})


@pytest.mark.parametrize("env", ["local", "test"])
def test_LocalETestDispensamOSegredo(env: str) -> None:
    assert load_org_settings({"SURA_ENV": env}).service_client_secret == ""


def test_LeOSegredoSemMostraLoNaRepresentacao() -> None:
    settings = load_org_settings({"SURA_ENV": "production", "SERVICE_CLIENT_SECRET": " s3gr3do "})

    assert settings.service_client_secret == "s3gr3do"
    assert "s3gr3do" not in repr(settings)


def test_SemSegredoNaoHaProvedor() -> None:
    assert build_service_token_provider(OrgSettings()) is None


def test_ProvedorPedeOTokenAAuthApiComOIdentificadorDoOrgApi() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        data = {"serviceToken": "token-emitido", "expiresIn": 900}
        return httpx.Response(200, json={"success": True, "data": data})

    settings = OrgSettings(
        auth_api_base_url="http://auth-api/api/v1/", service_client_secret="s3gr3do"
    )
    provider = build_service_token_provider(settings, transport=httpx.MockTransport(handler))

    assert provider is not None
    assert provider.token_for(FILES_AUDIENCE) == "token-emitido"
    assert requests[0].url.path == f"/api/v1/{SERVICE_TOKEN_PATH}"
    assert json.loads(requests[0].content) == {
        "serviceId": "estrutura-organizacional",
        "serviceSecret": "s3gr3do",
        "audience": "arquivos",
    }


def test_SemProvedorOClienteChamaSemToken() -> None:
    assert service_token_for(None, FILES_AUDIENCE) is None


def test_TokenDoDestinoArquivos() -> None:
    provider = FakeProvider()

    token = service_token_for(provider, FILES_AUDIENCE)  # type: ignore[arg-type]

    assert token is not None
    assert token() == "token-arquivos"
    assert provider.audiences == ["arquivos"]


def test_SemOTokenDaAuthApiAChamadaSegueSemEle() -> None:
    provider = FakeProvider(ServiceTokenUnavailableError())

    token = service_token_for(provider, FILES_AUDIENCE)  # type: ignore[arg-type]

    assert token is not None
    assert token() is None


def test_ComTokenDeServicoOUsuarioVaiNoCabecalhoProprio() -> None:
    headers = internal_call_headers("token-usuario", lambda: "token-servico")

    assert headers == {
        "Authorization": "Bearer token-servico",
        USER_TOKEN_HEADER: "Bearer token-usuario",
    }


def test_ComTokenDeServicoESemUsuarioSoVaiOTokenDeServico() -> None:
    assert internal_call_headers(None, lambda: "token-servico") == {
        "Authorization": "Bearer token-servico"
    }


@pytest.mark.parametrize("service_token", [None, lambda: None])
def test_SemTokenDeServicoOUsuarioSegueEmAuthorization(service_token) -> None:
    assert internal_call_headers("token-usuario", service_token) == {
        "Authorization": "Bearer token-usuario"
    }


@pytest.fixture
def with_provider(monkeypatch: pytest.MonkeyPatch):
    provider = FakeProvider()
    monkeypatch.setattr(dependencies, "build_service_token_provider", lambda settings: provider)
    _clear_caches()
    yield provider
    _clear_caches()


def _clear_caches() -> None:
    dependencies.get_service_token_provider.cache_clear()
    dependencies.get_files_api_client.cache_clear()
    dependencies.get_files_api_links_client.cache_clear()


def _capture(requests: list[httpx.Request], response: httpx.Response) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return response

    return httpx.MockTransport(handler)


def test_VinculoDaFotoLevaOTokenDeServicoDoDestinoArquivos(with_provider: FakeProvider) -> None:
    requests: list[httpx.Request] = []
    client = dependencies.get_files_api_links_client()
    client._client = httpx.Client(  # type: ignore[attr-defined]
        base_url="http://files-api/api/v1/", transport=_capture(requests, httpx.Response(204))
    )

    links = client.for_request("token-usuario", "corr-1")
    links.link("file-1", "prop-1")
    links.unlink("file-1", "prop-1")

    assert [request.method for request in requests] == ["PUT", "DELETE"]
    for request in requests:
        assert request.headers["Authorization"] == "Bearer token-arquivos"
        assert request.headers[USER_TOKEN_HEADER] == "Bearer token-usuario"
    assert set(with_provider.audiences) == {"arquivos"}


def test_UrlDeLeituraDaFotoLevaOTokenDeServicoDoDestinoArquivos(
    with_provider: FakeProvider,
) -> None:
    requests: list[httpx.Request] = []
    body = {"success": True, "data": {"url": READ_URL, "expiresAt": "2026-12-13T23:15:00Z"}}
    client = dependencies.get_files_api_client()
    client._client = httpx.Client(  # type: ignore[attr-defined]
        base_url="http://files-api/api/v1/",
        transport=_capture(requests, httpx.Response(200, json=body)),
    )

    assert client.for_request("token-usuario", "corr-1").resolve_read_url("file-1") == READ_URL
    assert requests[0].headers["Authorization"] == "Bearer token-arquivos"
    assert requests[0].headers[USER_TOKEN_HEADER] == "Bearer token-usuario"


def test_EmLocalOVinculoSegueComOTokenDoUsuario(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dependencies, "build_service_token_provider", lambda settings: None)
    _clear_caches()
    requests: list[httpx.Request] = []
    try:
        client = dependencies.get_files_api_links_client()
        client._client = httpx.Client(  # type: ignore[attr-defined]
            base_url="http://files-api/api/v1/",
            transport=_capture(requests, httpx.Response(204)),
        )
        client.for_request("token-usuario", "corr-1").link("file-1", "prop-1")
    finally:
        _clear_caches()

    assert requests[0].headers["Authorization"] == "Bearer token-usuario"
    assert USER_TOKEN_HEADER not in requests[0].headers
