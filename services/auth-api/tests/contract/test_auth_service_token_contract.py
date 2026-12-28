"""Contrato de `issueServiceToken` (SPEC-004, T011; ADR-031).

Cenarios de aceite 1.1 a 1.4 da historia de usuario 1 do spec.md, com o caso de uso real,
o cadastro em memoria e o conjunto de chaves de servico do processo.
"""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sura_common.service_auth import ServiceTokenVerifier

from auth_api.api.dependencies import (
    get_service_signing_key_set,
    get_service_token_service,
    get_signing_key_set,
)
from auth_api.application.service_client_registry import ServiceClientRegistry
from auth_api.application.service_token_service import ServiceTokenService
from auth_api.domain.audit import AuditEventType, AuditResourceType
from auth_api.infrastructure.repositories import InMemoryAuditRepository
from auth_api.main import app

PATH = "/api/v1/auth/service-tokens"
JWKS_PATH = "/api/v1/.well-known/jwks.json"
ISSUER = "sura-auth-api"
SEGREDO = "segredo-do-usuarios-com-mais-de-32-caracteres"
SEGREDO_ERRADO = "segredo-errado-qualquer-com-mais-de-32-caracteres"
FALHA_CODIGO = "AUTH_SERVICE_TOKEN_FAILED"
FALHA_MENSAGEM = "Não foi possível autenticar o serviço."


def _e_falha_de_credencial(resposta: Any) -> bool:
    corpo = resposta.json()
    return (
        resposta.status_code == 401
        and corpo["success"] is False
        and corpo["error"]["code"] == FALHA_CODIGO
        and corpo["error"]["message"] == FALHA_MENSAGEM
        and not corpo["error"].get("details")
    )


@dataclass
class Contexto:
    Client: TestClient
    Audit: InMemoryAuditRepository


def _hash(segredo: str) -> str:
    return hashlib.sha256(segredo.encode("utf-8")).hexdigest()


def _decode(segmento: str) -> dict[str, Any]:
    return json.loads(base64.urlsafe_b64decode(segmento + "=" * (-len(segmento) % 4)))


def _corpo(**campos: Any) -> dict[str, Any]:
    corpo = {"serviceId": "usuarios", "serviceSecret": SEGREDO, "audience": "autenticacao-e-acessos"}
    corpo.update(campos)
    return {chave: valor for chave, valor in corpo.items() if valor is not None}


@pytest.fixture
def contexto() -> Iterator[Contexto]:
    auditoria = InMemoryAuditRepository()
    servico = ServiceTokenService(
        registry=ServiceClientRegistry({"usuarios": [_hash(SEGREDO)]}),
        signing_keys=get_service_signing_key_set(),
        issuer=ISSUER,
        audit_repository=auditoria,
    )
    app.dependency_overrides[get_service_token_service] = lambda: servico

    try:
        yield Contexto(Client=TestClient(app), Audit=auditoria)
    finally:
        app.dependency_overrides.clear()


def test_Cenario11EmiteOTokenComAsClaimsEAValidade(contexto: Contexto) -> None:
    resposta = contexto.Client.post(PATH, json=_corpo())
    corpo = resposta.json()

    assert resposta.status_code == 200
    assert corpo["success"] is True
    assert set(corpo["data"]) == {"serviceToken", "tokenType", "expiresIn"}
    assert corpo["data"]["tokenType"] == "Bearer"
    assert corpo["data"]["expiresIn"] == 900

    cabecalho, carga, _ = corpo["data"]["serviceToken"].split(".")
    claims = _decode(carga)
    assert _decode(cabecalho)["alg"] == "RS256"
    assert claims["iss"] == ISSUER
    assert claims["sub"] == "usuarios"
    assert claims["aud"] == "autenticacao-e-acessos"
    assert claims["tokenUse"] == "service"
    assert claims["exp"] == claims["iat"] + 900


def test_Cenario12KidPublicadoDiferenteDoAccessTokenEAceitoPeloVerificador(contexto: Contexto) -> None:
    token = contexto.Client.post(PATH, json=_corpo(audience="arquivos")).json()["data"]["serviceToken"]
    kid = _decode(token.split(".")[0])["kid"]
    kids_publicados = [jwk["kid"] for jwk in contexto.Client.get(JWKS_PATH).json()["keys"]]

    assert kid in kids_publicados
    assert kid not in get_signing_key_set().public_kids

    verificador = ServiceTokenVerifier(
        fetch_jwks=lambda: contexto.Client.get(JWKS_PATH).json(),
        issuer=ISSUER,
        audience="arquivos",
    )
    assert verificador.verify(token) == "usuarios"


@pytest.mark.parametrize(
    ("corpo", "motivo"),
    [
        (_corpo(serviceSecret=SEGREDO_ERRADO), "invalidSecret"),
        (_corpo(serviceId="servico-desconhecido"), "unknownService"),
    ],
)
def test_Cenario13RecusaIdenticaEAuditadaSemOSegredo(
    contexto: Contexto, corpo: dict[str, Any], motivo: str
) -> None:
    resposta = contexto.Client.post(PATH, json=corpo)

    assert _e_falha_de_credencial(resposta)
    assert corpo["serviceSecret"] not in resposta.text

    (evento,) = contexto.Audit.list_events()
    assert evento.event_type == AuditEventType.SERVICE_TOKEN_DENIED
    assert evento.resource_type == AuditResourceType.SERVICE
    assert evento.resource_id == corpo["serviceId"]
    assert evento.reason == motivo
    assert evento.success is False
    assert corpo["serviceSecret"] not in repr(evento.metadata)


def test_Cenario13RespostasDoSegredoErradoEDoServicoNaoCadastradoSaoIguais(contexto: Contexto) -> None:
    segredo_errado = contexto.Client.post(PATH, json=_corpo(serviceSecret=SEGREDO_ERRADO))
    nao_cadastrado = contexto.Client.post(PATH, json=_corpo(serviceId="servico-desconhecido"))

    assert segredo_errado.status_code == nao_cadastrado.status_code == 401
    assert segredo_errado.content == nao_cadastrado.content
    assert segredo_errado.headers.get("content-type") == nao_cadastrado.headers.get("content-type")


def test_Cenario14DestinoForaDoCadastroComCredenciaisCertasRecebe400(contexto: Contexto) -> None:
    resposta = contexto.Client.post(PATH, json=_corpo(audience="servico-desconhecido"))

    assert resposta.status_code == 400
    assert resposta.json()["error"]["code"] == "VALIDATION_ERROR"
    assert resposta.json()["error"]["details"] == {"field": "audience"}
    assert "servico-desconhecido" not in resposta.text
    assert contexto.Audit.list_events() == []


def test_Cenario14CredenciaisEDestinoErradosRecebem401(contexto: Contexto) -> None:
    resposta = contexto.Client.post(
        PATH, json=_corpo(serviceSecret=SEGREDO_ERRADO, audience="servico-desconhecido")
    )

    assert _e_falha_de_credencial(resposta)


@pytest.mark.parametrize(
    ("corpo", "campo"),
    [
        ({**_corpo(), "extra": "x"}, "extra"),
        (_corpo(serviceSecret=None), "serviceSecret"),
        (_corpo(serviceId=None), "serviceId"),
        (_corpo(audience=None), "audience"),
        (_corpo(serviceSecret="curto-demais-1234567890"), "serviceSecret"),
        (_corpo(serviceSecret="x" * 257), "serviceSecret"),
        (_corpo(serviceId="Usuarios_API"), "serviceId"),
        (_corpo(audience="x" * 65), "audience"),
        (_corpo(serviceId=""), "serviceId"),
    ],
)
def test_CorpoInvalidoRecebe400SemEcoarOValor(
    contexto: Contexto, corpo: dict[str, Any], campo: str
) -> None:
    resposta = contexto.Client.post(PATH, json=corpo)

    assert resposta.status_code == 400
    assert resposta.json()["error"]["code"] == "VALIDATION_ERROR"
    assert resposta.json()["error"]["details"] == {"field": campo}
    for valor in corpo.values():
        if isinstance(valor, str) and len(valor) > 8:
            assert valor not in resposta.text
    assert contexto.Audit.list_events() == []


def test_EmissaoAceitaNaoGravaAuditoria(contexto: Contexto) -> None:
    # FR-016.
    assert contexto.Client.post(PATH, json=_corpo()).status_code == 200
    assert contexto.Audit.list_events() == []
