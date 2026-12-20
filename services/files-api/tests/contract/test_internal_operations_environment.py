"""Operacoes internas exigem o token de servico fora de `local` e `test` (ADR-031)."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from files_contract_support import (
    INVALID_TOKEN,
    READER_TOKEN,
    UNAVAILABLE_TOKEN,
    ContractContext,
)
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from files_api.api.dependencies import get_files_settings
from files_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    build_jwks_fetcher,
    get_service_token_verifier,
)
from files_api.main import app
from files_api.settings import load_files_settings

STRUCTURE = "estrutura-organizacional"
USERS = "usuarios"
AUTH = "autenticacao-e-acessos"
CHAT = "chat"
TASKS = "gerenciamento-de-tarefas"
PROTECTED_ENVS = ["development", "homologacao", "production"]
ISSUER = ServiceTokenIssuer()


def _use_environment(env: str, fetch_jwks: Any = ISSUER.jwks) -> None:
    settings = load_files_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-arquivos"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=fetch_jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_files_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _service_token(caller: str = STRUCTURE, **overrides: Any) -> str:
    return ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER, **overrides)


def _call(
    api: ContractContext,
    operation: str,
    file_id: str,
    service_token: str | None = None,
    user_token: str | None = None,
) -> Any:
    method, path = {
        "issueFileReadUrl": ("GET", f"/api/v1/files/{file_id}/read-url"),
        "linkFile": ("PUT", f"/api/v1/files/{file_id}/links/property/prop-1"),
        "unlinkFile": ("DELETE", f"/api/v1/files/{file_id}/links/property/prop-1"),
        "getFileSummary": ("GET", f"/api/v1/files/{file_id}/summary"),
    }[operation]
    headers = {}
    if service_token is not None:
        headers["Authorization"] = f"Bearer {service_token}"
    if user_token is not None:
        headers["X-Forwarded-Authorization"] = f"Bearer {user_token}"

    return api.client.request(method, path, headers=headers)


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]


OPERATIONS = sorted(INTERNAL_OPERATION_CONSUMERS)
SUCCESS_STATUS = {
    "issueFileReadUrl": 409,
    "linkFile": 204,
    "unlinkFile": 204,
    "getFileSummary": 200,
}


def test_ListaDeConsumidoresEAMesmaDoContratoDeArquivos() -> None:
    # `x-sura-consumidor` das operacoes com a tag `Interno` do contrato de Arquivos.
    assert INTERNAL_OPERATION_CONSUMERS == {
        "issueFileReadUrl": {STRUCTURE, CHAT, TASKS, USERS},
        "linkFile": {STRUCTURE, USERS, CHAT},
        "unlinkFile": {STRUCTURE, USERS, CHAT},
        "getFileSummary": {CHAT},
    }


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_SemCredencialDeServicoRetorna401(
    api: ContractContext, env: str, operation: str
) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment(env)
    api.resolver.calls.clear()

    response = _call(api, operation, file_id)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert api.resolver.calls == []
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize(
    "invalid_token",
    [
        "nao-e-um-jwt",
        # O access token do usuario nao vale como credencial de servico.
        READER_TOKEN,
        ISSUER.issue(caller=STRUCTURE, audience="usuarios"),
        _service_token(exp=1),
        _service_token(tokenUse="access"),
        _service_token(iss="outro-emissor"),
        ServiceTokenIssuer().issue(caller=STRUCTURE, audience=SERVICE_IDENTIFIER),
    ],
    ids=[
        "malformado",
        "token-de-usuario",
        "aud-de-outro-servico",
        "expirado",
        "nao-e-de-servico",
        "outro-emissor",
        "chave-desconhecida",
    ],
)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_CredencialDeServicoInvalidaRetorna401(
    api: ContractContext, operation: str, invalid_token: str
) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment("homologacao")

    response = _call(api, operation, file_id, service_token=invalid_token)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize(
    ("operation", "caller"),
    [
        ("issueFileReadUrl", AUTH),
        ("linkFile", AUTH),
        ("linkFile", TASKS),
        ("unlinkFile", AUTH),
        ("unlinkFile", TASKS),
        ("getFileSummary", AUTH),
        ("getFileSummary", STRUCTURE),
        ("getFileSummary", USERS),
        ("getFileSummary", TASKS),
    ],
)
def test_ServicoForaDaListaDeConsumidoresRetorna403(
    api: ContractContext, operation: str, caller: str
) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment("homologacao")

    response = _call(api, operation, file_id, service_token=_service_token(caller))

    assert response.status_code == 403
    assert _error_code(response) == "FORBIDDEN"
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize(
    ("operation", "caller"),
    [
        ("issueFileReadUrl", STRUCTURE),
        ("issueFileReadUrl", CHAT),
        ("issueFileReadUrl", TASKS),
        ("issueFileReadUrl", USERS),
        ("linkFile", STRUCTURE),
        ("linkFile", USERS),
        ("linkFile", CHAT),
        ("unlinkFile", STRUCTURE),
        ("unlinkFile", USERS),
        ("unlinkFile", CHAT),
        ("getFileSummary", CHAT),
    ],
)
def test_ComCredencialValidaRespondeEmTodosOsAmbientes(
    api: ContractContext, env: str, operation: str, caller: str
) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment(env)
    api.resolver.calls.clear()

    response = _call(api, operation, file_id, service_token=_service_token(caller))

    # A rota deixa de responder 404: a leitura de arquivo em quarentena responde 409.
    assert response.status_code == SUCCESS_STATUS[operation]
    # Sem usuario na chamada, a Auth API nao e consultada.
    assert api.resolver.calls == []


def test_TokenDoUsuarioVemEmXForwardedAuthorizationEEValidado(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment("homologacao")
    api.resolver.calls.clear()

    accepted = _call(api, "linkFile", file_id, _service_token(), user_token=READER_TOKEN)
    rejected = _call(api, "unlinkFile", file_id, _service_token(), user_token=INVALID_TOKEN)

    assert accepted.status_code == 204
    assert rejected.status_code == 401
    assert [token for token, _ in api.resolver.calls] == [READER_TOKEN, INVALID_TOKEN]
    assert api.repository.has_links(file_id)


def test_AuthApiForaAoValidarOUsuarioRetorna503(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment("homologacao")

    response = _call(api, "linkFile", file_id, _service_token(), user_token=UNAVAILABLE_TOKEN)

    assert response.status_code == 503


@pytest.mark.parametrize(
    "base_url",
    [
        # Valor do Compose e padrao deste servico: ja terminam em `/api/v1`.
        "http://auth-api:8000/api/v1",
        load_files_settings(
            {"SURA_ENV": "production", "SERVICE_CLIENT_SECRET": "segredo-arquivos"}
        ).auth_api_base_url,
    ],
    ids=["compose", "padrao"],
)
def test_JwkSetELidoNoCaminhoDaAuthApiSemDuplicarOPrefixo(base_url: str) -> None:
    urls: list[str] = []

    def auth_api(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        return httpx.Response(200, json={"keys": []})

    fetch_jwks = build_jwks_fetcher(base_url, 1.0, transport=httpx.MockTransport(auth_api))

    assert fetch_jwks() == {"keys": []}
    assert urls == [f"{base_url}/.well-known/jwks.json"]
    assert urls[0].count("/api/v1") == 1


def test_SemAsChavesDaAuthApiRetorna503(api: ContractContext) -> None:
    def unavailable() -> dict[str, Any]:
        raise RuntimeError("auth-api fora")

    file_id = api.create().json()["data"]["fileId"]
    _use_environment("homologacao", fetch_jwks=unavailable)

    response = _call(api, "linkFile", file_id, _service_token())

    assert response.status_code == 503
    assert _error_code(response) == "SERVICE_UNAVAILABLE"
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("env", ["local", "test"])
def test_EmLocalETestOTokenDeServicoNaoEExigido(api: ContractContext, env: str) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment(env)

    # Chamador antigo: access token do usuario em `Authorization`.
    assert api.link(file_id).status_code == 204
    assert api.read_url(file_id).status_code == 409
    # Chamador novo: access token do usuario em `X-Forwarded-Authorization`.
    assert _call(api, "unlinkFile", file_id, user_token=READER_TOKEN).status_code == 204
    assert _call(api, "linkFile", file_id, user_token=INVALID_TOKEN).status_code == 401


@pytest.mark.parametrize("env", ["local", "test"])
def test_EmLocalETestAChamadaInternaSemUsuarioPassa(api: ContractContext, env: str) -> None:
    # Rotina de fundo (verificacao e expurgo dos anexos do Chat, SPEC-029): sem nenhum
    # token, como fora desses ambientes ela vem so com o token de servico.
    file_id = api.create().json()["data"]["fileId"]
    _use_environment(env)

    assert _call(api, "issueFileReadUrl", file_id).status_code == 409
    assert _call(api, "getFileSummary", file_id).status_code == 200
    assert _call(api, "unlinkFile", file_id).status_code == 204


def test_CriacaoDoRegistroNaoDependeDoAmbiente(api: ContractContext) -> None:
    _use_environment("production")

    assert api.create().status_code == 201


def test_DetalheEPreVisualizacaoNaoDependemDoAmbiente(api: ContractContext) -> None:
    # Sao operacoes publicas, com a permissao do proprio usuario (TASK-ARQ-003).
    file_id = api.create().json()["data"]["fileId"]
    _use_environment("production")

    assert api.get_file(file_id).status_code == 200
    assert api.preview_url(file_id).status_code == 409
