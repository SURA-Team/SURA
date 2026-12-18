"""Caso de uso da emissao do token de servico (SPEC-004, T013; pesquisa, R1 e R5)."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
from datetime import UTC, datetime

import pytest
from sura_common.service_auth import ServiceTokenVerifier

from auth_api.application.service_client_registry import ServiceClientRegistry
from auth_api.application.service_token_service import (
    SERVICE_TOKEN_TTL_SECONDS,
    OwnServiceTokenSigner,
    ServiceAudienceNotRegisteredError,
    ServiceTokenFailedError,
    ServiceTokenService,
)
from auth_api.application.signing_keys import SigningKeySet, generate_private_key
from auth_api.domain.audit import AuditEventType, AuditResourceType
from auth_api.domain.service_client import AUTH_SERVICE_ID
from auth_api.infrastructure.repositories import InMemoryAuditRepository

SEGREDO = "segredo-do-usuarios-com-mais-de-32-caracteres"
OUTRO_SEGREDO = "outro-segredo-qualquer-com-mais-de-32-caracteres"
AGORA = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
CORRELACAO = "corr-spec-004"


def _hash(segredo: str) -> str:
    return hashlib.sha256(segredo.encode("utf-8")).hexdigest()


def _decode(segmento: str) -> dict:
    return json.loads(base64.urlsafe_b64decode(segmento + "=" * (-len(segmento) % 4)))


class FalhaNaAuditoria:
    def record(self, event: object) -> None:
        raise RuntimeError("auditoria fora")


@pytest.fixture(scope="module")
def chaves() -> SigningKeySet:
    return SigningKeySet(generate_private_key())


@pytest.fixture
def auditoria() -> InMemoryAuditRepository:
    return InMemoryAuditRepository()


@pytest.fixture
def servico(chaves: SigningKeySet, auditoria: InMemoryAuditRepository) -> ServiceTokenService:
    return ServiceTokenService(
        registry=ServiceClientRegistry({"usuarios": [_hash(SEGREDO)]}),
        signing_keys=chaves,
        issuer="sura-auth-api",
        audit_repository=auditoria,
        clock=lambda: AGORA,
    )


def test_EmiteComAsClaimsEAValidadeDoDataModel(servico: ServiceTokenService, chaves: SigningKeySet) -> None:
    emitido = servico.issue("usuarios", SEGREDO, "autenticacao-e-acessos", correlation_id=CORRELACAO)
    cabecalho, carga, assinatura = emitido.token.split(".")
    iat = int(AGORA.timestamp())

    assert emitido.expires_in == SERVICE_TOKEN_TTL_SECONDS == 900
    assert _decode(cabecalho) == {"alg": "RS256", "typ": "JWT", "kid": chaves.kid}
    assert _decode(carga) == {
        "iss": "sura-auth-api",
        "sub": "usuarios",
        "aud": "autenticacao-e-acessos",
        "tokenUse": "service",
        "iat": iat,
        "exp": iat + 900,
    }
    assert chaves.verify(
        chaves.kid,
        f"{cabecalho}.{carga}".encode("ascii"),
        base64.urlsafe_b64decode(assinatura + "=" * (-len(assinatura) % 4)),
    )


def test_EmissaoAceitaNaoGravaAuditoria(servico: ServiceTokenService, auditoria: InMemoryAuditRepository) -> None:
    servico.issue("usuarios", SEGREDO, "arquivos", correlation_id=CORRELACAO)

    assert auditoria.list_events() == []


@pytest.mark.parametrize(
    ("service_id", "segredo", "motivo"),
    [
        ("usuarios", OUTRO_SEGREDO, "invalidSecret"),
        ("servico-desconhecido", SEGREDO, "unknownService"),
        ("estrutura-organizacional", SEGREDO, "invalidSecret"),
    ],
)
def test_RecusaLevantaFalhaEGravaServiceTokenDenied(
    servico: ServiceTokenService,
    auditoria: InMemoryAuditRepository,
    service_id: str,
    segredo: str,
    motivo: str,
) -> None:
    with pytest.raises(ServiceTokenFailedError):
        servico.issue(service_id, segredo, "autenticacao-e-acessos", correlation_id=CORRELACAO)

    (evento,) = auditoria.list_events()
    assert evento.event_type == AuditEventType.SERVICE_TOKEN_DENIED
    assert evento.resource_type == AuditResourceType.SERVICE
    assert evento.resource_id == service_id
    assert evento.reason == motivo
    assert evento.success is False
    assert evento.user_id is None
    assert evento.correlation_id == CORRELACAO
    assert evento.created_at == AGORA
    assert segredo not in repr(evento.metadata)
    assert _hash(segredo) not in repr(evento.metadata)


def test_DestinoForaDoCadastroSoDepoisDasCredenciais(
    servico: ServiceTokenService, auditoria: InMemoryAuditRepository
) -> None:
    # Pesquisa, R1: credenciais certas e destino errado -> 400; os dois errados -> 401.
    with pytest.raises(ServiceAudienceNotRegisteredError):
        servico.issue("usuarios", SEGREDO, "servico-desconhecido", correlation_id=CORRELACAO)

    assert auditoria.list_events() == []

    with pytest.raises(ServiceTokenFailedError):
        servico.issue("usuarios", OUTRO_SEGREDO, "servico-desconhecido", correlation_id=CORRELACAO)

    with pytest.raises(ServiceAudienceNotRegisteredError):
        servico.issue("usuarios", SEGREDO, "sura", correlation_id=CORRELACAO)


def test_FalhaNaAuditoriaNaoMudaARecusa(chaves: SigningKeySet) -> None:
    servico = ServiceTokenService(
        registry=ServiceClientRegistry({"usuarios": [_hash(SEGREDO)]}),
        signing_keys=chaves,
        issuer="sura-auth-api",
        audit_repository=FalhaNaAuditoria(),
        clock=lambda: AGORA,
    )

    with pytest.raises(ServiceTokenFailedError):
        servico.issue("usuarios", OUTRO_SEGREDO, "arquivos", correlation_id=CORRELACAO)


def test_LogsDeEmissaoEDeRecusaSemSegredoHashChaveNemToken(
    servico: ServiceTokenService, chaves: SigningKeySet, caplog: pytest.LogCaptureFixture
) -> None:
    # FR-012 e SC-006.
    with caplog.at_level(logging.DEBUG):
        emitido = servico.issue("usuarios", SEGREDO, "arquivos", correlation_id=CORRELACAO)
        with pytest.raises(ServiceTokenFailedError):
            servico.issue("usuarios", OUTRO_SEGREDO, "arquivos", correlation_id=CORRELACAO)
        with pytest.raises(ServiceTokenFailedError):
            servico.issue("servico-desconhecido", SEGREDO, "arquivos", correlation_id=CORRELACAO)
        with pytest.raises(ServiceAudienceNotRegisteredError):
            servico.issue("usuarios", SEGREDO, "servico-desconhecido", correlation_id=CORRELACAO)

    emissao = [r for r in caplog.records if r.levelno == logging.INFO]
    recusas = [r for r in caplog.records if r.levelno == logging.WARNING]

    assert len(emissao) == 1
    assert emissao[0].service_id == "usuarios"
    assert emissao[0].audience == "arquivos"
    assert emissao[0].kid == chaves.kid
    assert emissao[0].correlation_id == CORRELACAO
    assert [r.reason for r in recusas] == ["invalidSecret", "unknownService", "audienceNotRegistered"]

    proibidos = [SEGREDO, OUTRO_SEGREDO, _hash(SEGREDO), _hash(OUTRO_SEGREDO), emitido.token]
    proibidos += emitido.token.split(".")
    for registro in caplog.records:
        texto = f"{registro.getMessage()} {registro.__dict__}"
        for valor in proibidos:
            assert valor not in texto
        assert "BEGIN PRIVATE KEY" not in texto


# --- Token da propria Auth API (DEC-118 q1; TASK-USER-034) -------------------------------


def test_AssinaOProprioTokenComAChaveDosTokensDeServico(chaves: SigningKeySet) -> None:
    # A Auth API chama as rotas internas do Servico de Usuarios com um token que ela mesma
    # assina, sem pedido nem segredo (DEC-118 q1, Eduardo Kipper, 2026-12-15).
    assinador = OwnServiceTokenSigner(signing_keys=chaves, issuer="sura-auth-api", clock=lambda: AGORA)

    emitido = assinador.issue_own("usuarios", correlation_id=CORRELACAO)
    cabecalho, carga, assinatura = emitido.token.split(".")
    iat = int(AGORA.timestamp())

    assert AUTH_SERVICE_ID == "autenticacao-e-acessos"
    assert emitido.expires_in == SERVICE_TOKEN_TTL_SECONDS
    assert _decode(cabecalho) == {"alg": "RS256", "typ": "JWT", "kid": chaves.kid}
    assert _decode(carga) == {
        "iss": "sura-auth-api",
        "sub": "autenticacao-e-acessos",
        "aud": "usuarios",
        "tokenUse": "service",
        "iat": iat,
        "exp": iat + SERVICE_TOKEN_TTL_SECONDS,
    }
    assert chaves.verify(
        chaves.kid,
        f"{cabecalho}.{carga}".encode("ascii"),
        base64.urlsafe_b64decode(assinatura + "=" * (-len(assinatura) % 4)),
    )


def test_OProprioTokenEAceitoPeloVerificadorDosServicos(chaves: SigningKeySet) -> None:
    # O mesmo verificador que o Servico de Usuarios usa nas rotas internas (sura-common).
    token = OwnServiceTokenSigner(signing_keys=chaves, issuer="sura-auth-api").issue_own("usuarios").token
    verificador = ServiceTokenVerifier(
        fetch_jwks=chaves.to_jwks, issuer="sura-auth-api", audience="usuarios"
    )

    assert verificador.verify(token) == "autenticacao-e-acessos"


def test_OProprioTokenRecusaDestinoForaDoCadastro(chaves: SigningKeySet) -> None:
    assinador = OwnServiceTokenSigner(signing_keys=chaves, issuer="sura-auth-api")

    with pytest.raises(ServiceAudienceNotRegisteredError):
        assinador.issue_own("servico-desconhecido")


def test_OAssinadorNaoMostraAChaveNoRepr(chaves: SigningKeySet) -> None:
    assert chaves.kid not in repr(OwnServiceTokenSigner(signing_keys=chaves, issuer="sura-auth-api"))
