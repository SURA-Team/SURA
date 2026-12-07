"""Token de servico nas quatro rotas internas da Auth API (SPEC-004, T021; ADR-031).

Cenarios de aceite 2.1 a 2.5 da historia de usuario 2 do spec.md e FR-013, no desenho de
services/users-api/tests/contract/test_internal_service_auth_contract.py. Os servicos de
aplicacao das rotas sao substituidos por dubles: aqui so importa a autenticacao do
servico chamador.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sura_common.service_auth.testing import ServiceTokenIssuer

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_authorization_service,
    get_service_signing_key_set,
    get_service_token_service,
    get_temporary_password_service,
)
from auth_api.api.internal_auth import INTERNAL_OPERATION_CONSUMERS, SERVICE_IDENTIFIER
from auth_api.application.service_client_registry import ServiceClientRegistry
from auth_api.application.service_token_service import ServiceTokenService
from auth_api.application.signing_keys import SigningKeySet, generate_private_key
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import InMemoryAuditRepository
from auth_api.main import app
from auth_api.settings import AuthSettings

ISSUER = "sura-auth-api"
USUARIOS = "usuarios"
ARQUIVOS = "arquivos"
SEGREDO = "segredo-do-usuarios-com-mais-de-32-caracteres"
FALHA_401 = "AUTH_ACCESS_TOKEN_FAILED"
USER_ID = "user-001"

# `x-sura-consumidor` das operacoes com tag `Interno` que exigem `serviceToken` no
# contrato de Autenticacao e Acessos (docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).
CONTRACT_CONSUMERS = {
    "invalidateAuthorizationCache": {USUARIOS},
    "revokeUserSessions": {USUARIOS},
    "issueTemporaryPassword": {USUARIOS},
    "revokeTemporaryPassword": {USUARIOS},
}

REQUESTS: dict[str, tuple[str, dict[str, Any], int]] = {
    "invalidateAuthorizationCache": (
        "/api/v1/auth/authorization-cache/invalidations",
        {"json": {"all": True}},
        204,
    ),
    "revokeUserSessions": (
        f"/api/v1/auth/users/{USER_ID}/sessions/revoke",
        {"headers": {"Idempotency-Key": "inativacao-1"}},
        200,
    ),
    "issueTemporaryPassword": (
        f"/api/v1/auth/users/{USER_ID}/temporary-password",
        {"headers": {"Idempotency-Key": "convite-1"}},
        200,
    ),
    "revokeTemporaryPassword": (
        f"/api/v1/auth/users/{USER_ID}/temporary-password/revoke",
        {"headers": {"Idempotency-Key": "cancelamento-1"}},
        200,
    ),
}
OPERATIONS = list(REQUESTS)
RESTRICTED_ENVIRONMENTS = ["development", "production"]


@dataclass
class Dubles:
    calls: list[str] = field(default_factory=list)

    # AuthService
    def revoke_user_on_inactivation(self, user_id: str, **kwargs: Any) -> None:
        self.calls.append("revokeUserSessions")

    # TemporaryPasswordService
    def issue(self, user_id: str, **kwargs: Any) -> Any:
        self.calls.append("issueTemporaryPassword")
        return SimpleNamespace(expires_at=datetime(2026, 12, 3, 12, 0, tzinfo=UTC))

    def revoke(self, user_id: str, **kwargs: Any) -> None:
        self.calls.append("revokeTemporaryPassword")

    # AuthorizationService
    def invalidate_all(self) -> None:
        self.calls.append("invalidateAuthorizationCache")

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None:
        self.calls.append("invalidateAuthorizationCache")


@dataclass
class Contexto:
    client: TestClient
    dubles: Dubles
    keys: SigningKeySet

    def usar_ambiente(self, ambiente: str) -> None:
        app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(sura_env=ambiente)

    def chamar(
        self, operacao: str, token: str | None = None, headers: dict[str, str] | None = None
    ) -> Any:
        path, kwargs, _ = REQUESTS[operacao]
        todos = dict(kwargs.get("headers", {}))
        if token is not None:
            todos["Authorization"] = f"Bearer {token}"
        todos.update(headers or {})
        return self.client.post(path, **{**kwargs, "headers": todos})


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _assinar(keys: SigningKeySet, **claims: Any) -> str:
    """Token assinado com a chave de servico vigente; `claims` troca ou remove (None)."""

    agora = int(time.time())
    carga: dict[str, Any] = {
        "iss": ISSUER,
        "sub": USUARIOS,
        "aud": SERVICE_IDENTIFIER,
        "tokenUse": "service",
        "iat": agora,
        "exp": agora + 900,
    }
    carga.update(claims)
    carga = {nome: valor for nome, valor in carga.items() if valor is not None}
    cabecalho = {"alg": "RS256", "typ": "JWT", "kid": keys.kid}
    entrada = ".".join(_b64url(json.dumps(p).encode()) for p in (cabecalho, carga))
    return f"{entrada}.{_b64url(keys.sign(entrada.encode('ascii')))}"


def _access_token_de_usuario() -> str:
    usuario = User(
        user_id=USER_ID,
        email="alice@example.com",
        password_hash="x",
        status=UserStatus.ACTIVE,
        roles=("operador",),
    )
    return JwtTokenService(settings=AuthSettings()).generate_access_token(usuario, session_id="s-1")


@pytest.fixture
def contexto() -> Iterator[Contexto]:
    dubles = Dubles()
    app.dependency_overrides[get_auth_service] = lambda: dubles
    app.dependency_overrides[get_temporary_password_service] = lambda: dubles
    app.dependency_overrides[get_authorization_service] = lambda: dubles
    app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(sura_env="development")

    try:
        yield Contexto(TestClient(app), dubles, get_service_signing_key_set())
    finally:
        app.dependency_overrides.clear()


def _assert_401(resposta: Any) -> None:
    assert resposta.status_code == 401
    corpo = resposta.json()
    assert corpo["success"] is False
    assert corpo["error"]["code"] == FALHA_401
    assert not corpo["error"].get("details")


# --- Cenario 2.1 ---------------------------------------------------------------------


@pytest.mark.parametrize("ambiente", RESTRICTED_ENVIRONMENTS)
@pytest.mark.parametrize("operacao", OPERATIONS)
@pytest.mark.parametrize(
    "caso",
    [
        "semToken",
        "malformado",
        "outraChave",
        "expirado",
        "audDeOutroServico",
        "semTokenUse",
        "issuerErrado",
        "accessTokenDeUsuario",
    ],
)
def test_Cenario21TokenAusenteOuInvalidoRecebe401NuncaQuatrocentosEQuatro(
    contexto: Contexto, ambiente: str, operacao: str, caso: str
) -> None:
    contexto.usar_ambiente(ambiente)
    keys = contexto.keys
    tokens = {
        "semToken": None,
        "malformado": "nao-e-um-jwt",
        "outraChave": ServiceTokenIssuer(issuer=ISSUER).issue(caller=USUARIOS, audience=SERVICE_IDENTIFIER),
        "expirado": _assinar(keys, iat=int(time.time()) - 2000, exp=int(time.time()) - 1100),
        "audDeOutroServico": _assinar(keys, aud=ARQUIVOS),
        "semTokenUse": _assinar(keys, tokenUse=None),
        "issuerErrado": _assinar(keys, iss="outro-emissor"),
        "accessTokenDeUsuario": _access_token_de_usuario(),
    }

    resposta = contexto.chamar(operacao, tokens[caso])

    _assert_401(resposta)
    assert contexto.dubles.calls == []


def test_Cenario21AccessTokenAssinadoComAChaveDeServicoTambemERecusado(contexto: Contexto) -> None:
    # Mesmo com a chave de servico, sem `tokenUse: service` e com `aud: sura`.
    token = _assinar(contexto.keys, aud="sura", tokenUse=None, sessionId="s-1", roles=["operador"])

    _assert_401(contexto.chamar("revokeUserSessions", token))


# --- Cenario 2.2 ---------------------------------------------------------------------


@pytest.mark.parametrize("ambiente", RESTRICTED_ENVIRONMENTS)
@pytest.mark.parametrize("operacao", OPERATIONS)
def test_Cenario22TokenValidoDeUsuariosRespondeComoHoje(
    contexto: Contexto, ambiente: str, operacao: str
) -> None:
    contexto.usar_ambiente(ambiente)

    resposta = contexto.chamar(operacao, _assinar(contexto.keys))

    assert resposta.status_code == REQUESTS[operacao][2]
    assert contexto.dubles.calls == [operacao]


# --- Cenario 2.3 ---------------------------------------------------------------------


@pytest.mark.parametrize("ambiente", RESTRICTED_ENVIRONMENTS)
@pytest.mark.parametrize("operacao", OPERATIONS)
def test_Cenario23TokenValidoDeServicoNaoAutorizadoRecebe403SemDetails(
    contexto: Contexto, ambiente: str, operacao: str
) -> None:
    contexto.usar_ambiente(ambiente)

    resposta = contexto.chamar(operacao, _assinar(contexto.keys, sub=ARQUIVOS))

    assert resposta.status_code == 403
    corpo = resposta.json()
    assert corpo["success"] is False
    assert corpo["error"]["code"] == "FORBIDDEN"
    assert not corpo["error"].get("details")
    assert contexto.dubles.calls == []


# --- Cenario 2.4 ---------------------------------------------------------------------


@pytest.mark.parametrize("ambiente", ["local", "test"])
@pytest.mark.parametrize("operacao", OPERATIONS)
def test_Cenario24LocalETestSemTokenRespondemComoHoje(
    contexto: Contexto, ambiente: str, operacao: str
) -> None:
    contexto.usar_ambiente(ambiente)

    resposta = contexto.chamar(operacao)

    assert resposta.status_code == REQUESTS[operacao][2]
    assert contexto.dubles.calls == [operacao]


# --- Cenario 2.5 ---------------------------------------------------------------------


def test_Cenario25ConsumidoresIguaisAoContrato() -> None:
    assert SERVICE_IDENTIFIER == "autenticacao-e-acessos"
    assert {op: set(consumers) for op, consumers in INTERNAL_OPERATION_CONSUMERS.items()} == (
        CONTRACT_CONSUMERS
    )


def _rotas_do_app(routes: Any) -> Iterator[Any]:
    # A partir do FastAPI 0.165, cada router incluido aparece em `app.routes` como um
    # `_IncludedRouter`, com as rotas em `original_router`; antes, as rotas vinham soltas.
    # Descer nos routers incluidos funciona nas duas versoes e cobre routers novos.
    for route in routes:
        incluido = getattr(route, "original_router", None)
        if incluido is not None:
            yield from _rotas_do_app(incluido.routes)
        else:
            yield route


def test_Cenario25SoAsOperacoesInternasExigemOTokenDeServico(contexto: Contexto) -> None:
    # Toda rota da Auth API que responde 401 sem token de servico em `development` e uma
    # das quatro operacoes internas, e nenhuma outra rota usa a dependencia.
    from auth_api.api import internal_auth

    protegidas = {
        route.name
        for route in _rotas_do_app(app.routes)
        if any(
            getattr(dep.call, internal_auth.OPERATION_ID_ATTRIBUTE, None) is not None
            for dep in getattr(getattr(route, "dependant", None), "dependencies", [])
        )
    }

    assert protegidas == {
        "invalidate_authorization_cache",
        "revoke_user_sessions",
        "issue_temporary_password",
        "revoke_temporary_password",
    }


# --- FR-013: X-Forwarded-Authorization nao e lido ------------------------------------


def test_SoXForwardedAuthorizationComAccessTokenRecebe401(contexto: Contexto) -> None:
    resposta = contexto.chamar(
        "revokeUserSessions",
        headers={"X-Forwarded-Authorization": f"Bearer {_access_token_de_usuario()}"},
    )

    _assert_401(resposta)


def test_TokenDeServicoValidoComXForwardedAuthorizationInvalidoEAceito(contexto: Contexto) -> None:
    resposta = contexto.chamar(
        "revokeUserSessions",
        _assinar(contexto.keys),
        headers={"X-Forwarded-Authorization": "Bearer lixo-qualquer"},
    )

    assert resposta.status_code == 200


# --- Ponta a ponta -------------------------------------------------------------------


def test_TokenEmitidoPorIssueServiceTokenAbreARotaInterna(contexto: Contexto) -> None:
    emissao = ServiceTokenService(
        registry=ServiceClientRegistry({USUARIOS: [hashlib.sha256(SEGREDO.encode()).hexdigest()]}),
        signing_keys=contexto.keys,
        issuer=ISSUER,
        audit_repository=InMemoryAuditRepository(),
    )
    app.dependency_overrides[get_service_token_service] = lambda: emissao

    token = contexto.client.post(
        "/api/v1/auth/service-tokens",
        json={"serviceId": USUARIOS, "serviceSecret": SEGREDO, "audience": SERVICE_IDENTIFIER},
    ).json()["data"]["serviceToken"]

    resposta = contexto.chamar("issueTemporaryPassword", token)

    assert resposta.status_code == 200
    assert contexto.dubles.calls == ["issueTemporaryPassword"]


def test_TokenEmitidoParaOutroDestinoNaoAbreARotaInterna(contexto: Contexto) -> None:
    emissao = ServiceTokenService(
        registry=ServiceClientRegistry({USUARIOS: [hashlib.sha256(SEGREDO.encode()).hexdigest()]}),
        signing_keys=contexto.keys,
        issuer=ISSUER,
        audit_repository=InMemoryAuditRepository(),
    )
    token = emissao.issue(USUARIOS, SEGREDO, ARQUIVOS).token

    _assert_401(contexto.chamar("issueTemporaryPassword", token))


# --- Log da recusa (FR-012) ----------------------------------------------------------


def test_LogDaRecusaTrazOperacaoEMotivoSemOToken(
    contexto: Contexto, caplog: pytest.LogCaptureFixture
) -> None:
    invalido = _assinar(contexto.keys, aud=ARQUIVOS)
    nao_autorizado = _assinar(contexto.keys, sub=ARQUIVOS)

    with caplog.at_level(logging.WARNING, logger="auth_api.api.internal_auth"):
        contexto.chamar("revokeUserSessions")
        contexto.chamar("revokeUserSessions", invalido)
        contexto.chamar("issueTemporaryPassword", nao_autorizado)

    registros = [r for r in caplog.records if r.name == "auth_api.api.internal_auth"]
    assert [(r.operation_id, r.reason) for r in registros] == [
        ("revokeUserSessions", "missingToken"),
        ("revokeUserSessions", "invalidToken"),
        ("issueTemporaryPassword", "serviceNotAllowed"),
    ]
    assert registros[2].caller == ARQUIVOS
    for registro in registros:
        texto = f"{registro.getMessage()} {registro.__dict__}"
        for token in (invalido, nao_autorizado):
            assert token not in texto
            assert token.split(".")[2] not in texto


def test_ChaveDeOutroConjuntoNaoVazaNoCorpo(contexto: Contexto) -> None:
    outra = SigningKeySet(generate_private_key())

    resposta = contexto.chamar("revokeUserSessions", _assinar(outra))

    _assert_401(resposta)
    assert "PRIVATE" not in resposta.text


# --- Falha na carga das chaves de servico ------------------------------------------


@pytest.fixture
def chave_de_servico_quebrada(
    contexto: Contexto, monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> Contexto:
    # Depende de `contexto`, que precisa das chaves validas para montar o cenario.
    monkeypatch.setenv("SERVICE_TOKEN_PRIVATE_KEY_FILE", str(tmp_path / "inexistente.pem"))
    return contexto


@pytest.mark.parametrize("ambiente", RESTRICTED_ENVIRONMENTS)
@pytest.mark.parametrize("operacao", OPERATIONS)
def test_FalhaNaCargaDasChavesDeServicoRecebe503(
    chave_de_servico_quebrada: Contexto, ambiente: str, operacao: str
) -> None:
    contexto = chave_de_servico_quebrada
    contexto.usar_ambiente(ambiente)

    resposta = contexto.chamar(operacao, token=_assinar(contexto.keys))

    assert resposta.status_code == 503
    corpo = resposta.json()
    assert corpo["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "BEGIN" not in resposta.text
    assert contexto.dubles.calls == []


@pytest.mark.parametrize("ambiente", RESTRICTED_ENVIRONMENTS)
def test_SemTokenRecebe401MesmoComAChaveDeServicoQuebrada(
    chave_de_servico_quebrada: Contexto, ambiente: str
) -> None:
    contexto = chave_de_servico_quebrada
    contexto.usar_ambiente(ambiente)

    _assert_401(contexto.chamar("invalidateAuthorizationCache"))


@pytest.mark.parametrize("ambiente", ["local", "test"])
@pytest.mark.parametrize("operacao", OPERATIONS)
def test_LocalETestNaoCarregamAsChavesDeServico(
    chave_de_servico_quebrada: Contexto, ambiente: str, operacao: str
) -> None:
    contexto = chave_de_servico_quebrada
    contexto.usar_ambiente(ambiente)

    resposta = contexto.chamar(operacao)

    assert resposta.status_code == REQUESTS[operacao][2]
    assert contexto.dubles.calls == [operacao]
