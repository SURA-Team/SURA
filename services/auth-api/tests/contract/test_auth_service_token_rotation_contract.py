"""Rotacao da chave de servico e troca do segredo (SPEC-004, T026; ADR-031, ADR-005).

Cenarios de aceite 3.1 a 3.3 da historia de usuario 3 do spec.md. A chave de servico
girada e montada pela carga real (`load_service_signing_key_set`), com a chave anterior em
`SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES`, como no procedimento do README.
"""

from __future__ import annotations

import hashlib
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_service_signing_key_loader,
    get_service_token_service,
    get_signing_key_set,
)
from auth_api.application.service_client_registry import ServiceClientRegistry
from auth_api.application.service_token_service import ServiceTokenService
from auth_api.application.signing_keys import (
    SigningKeySet,
    compute_kid,
    generate_private_key,
    load_service_signing_key_set,
)
from auth_api.infrastructure.repositories import InMemoryAuditRepository
from auth_api.main import app
from auth_api.settings import AuthSettings

ISSUER = "sura-auth-api"
JWKS_PATH = "/api/v1/.well-known/jwks.json"
ME_PATH = "/api/v1/auth/me"
ISSUE_PATH = "/api/v1/auth/service-tokens"
REVOKE_PATH = "/api/v1/auth/users/user-001/sessions/revoke"
SEGREDO_ANTIGO = "segredo-antigo-do-usuarios-com-mais-de-32-caracteres"
SEGREDO_NOVO = "segredo-novo-do-usuarios-com-mais-de-32-caracteres"


def _hash(segredo: str) -> str:
    return hashlib.sha256(segredo.encode("utf-8")).hexdigest()


def _gravar_privada(caminho: Path, chave: rsa.RSAPrivateKey) -> str:
    caminho.write_bytes(
        chave.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return str(caminho)


def _gravar_publica(caminho: Path, chave: rsa.RSAPrivateKey) -> str:
    caminho.write_bytes(
        chave.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    return str(caminho)


def _emissor(chaves: SigningKeySet, *, hashes: list[str] | None = None, clock: Any = None) -> ServiceTokenService:
    kwargs: dict[str, Any] = {} if clock is None else {"clock": clock}
    return ServiceTokenService(
        registry=ServiceClientRegistry({"usuarios": hashes or [_hash(SEGREDO_ANTIGO)]}),
        signing_keys=chaves,
        issuer=ISSUER,
        audit_repository=InMemoryAuditRepository(),
        **kwargs,
    )


@dataclass
class Revogacoes:
    calls: list[str] = field(default_factory=list)

    def revoke_user_on_inactivation(self, user_id: str, **kwargs: Any) -> None:
        self.calls.append(user_id)


@dataclass
class Rotacao:
    client: TestClient
    anterior: rsa.RSAPrivateKey
    nova: rsa.RSAPrivateKey
    girado: SigningKeySet

    def revogar(self, token: str) -> Any:
        return self.client.post(
            REVOKE_PATH,
            headers={"Authorization": f"Bearer {token}", "Idempotency-Key": f"k-{time.time_ns()}"},
        )


@pytest.fixture
def rotacao(tmp_path: Path) -> Iterator[Rotacao]:
    anterior = generate_private_key()
    nova = generate_private_key()
    girado = load_service_signing_key_set(
        AuthSettings(
            sura_env="development",
            service_token_private_key_file=_gravar_privada(tmp_path / "nova.pem", nova),
            service_token_additional_public_key_files=(
                _gravar_publica(tmp_path / "anterior.pub.pem", anterior),
            ),
        ),
        access_token_keys=get_signing_key_set(),
    )
    app.dependency_overrides[get_service_signing_key_loader] = lambda: lambda: girado
    app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(sura_env="development")
    revogacoes = Revogacoes()
    app.dependency_overrides[get_auth_service] = lambda: revogacoes

    try:
        yield Rotacao(TestClient(app), anterior, nova, girado)
    finally:
        app.dependency_overrides.clear()


# --- Cenario 3.1 ---------------------------------------------------------------------


def test_Cenario31JwksTrazAsDuasChavesDeServicoDuranteARotacao(rotacao: Rotacao) -> None:
    kids = [jwk["kid"] for jwk in rotacao.client.get(JWKS_PATH).json()["keys"]]

    assert compute_kid(rotacao.anterior.public_key()) in kids
    assert compute_kid(rotacao.nova.public_key()) in kids
    assert rotacao.girado.kid == compute_kid(rotacao.nova.public_key())


def test_Cenario31TokenAssinadoComAChaveAnteriorContinuaAceito(rotacao: Rotacao) -> None:
    # Emitido antes da troca, com a chave anterior ainda vigente.
    token_antigo = _emissor(SigningKeySet(rotacao.anterior)).issue(
        "usuarios", SEGREDO_ANTIGO, "autenticacao-e-acessos"
    ).token
    token_novo = _emissor(rotacao.girado).issue(
        "usuarios", SEGREDO_ANTIGO, "autenticacao-e-acessos"
    ).token

    assert rotacao.revogar(token_antigo).status_code == 200
    assert rotacao.revogar(token_novo).status_code == 200


def test_Cenario31TokenDaChaveAnteriorValeSoAteExpirar(rotacao: Rotacao) -> None:
    emitido_ha_16_minutos = datetime.fromtimestamp(time.time() - 16 * 60, tz=UTC)
    token_vencido = _emissor(SigningKeySet(rotacao.anterior), clock=lambda: emitido_ha_16_minutos).issue(
        "usuarios", SEGREDO_ANTIGO, "autenticacao-e-acessos"
    ).token

    resposta = rotacao.revogar(token_vencido)

    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_Cenario31SemAChaveAnteriorNaConfiguracaoOTokenAntigoERecusado(rotacao: Rotacao) -> None:
    # Fim da janela: a chave anterior sai da configuracao.
    token_antigo = _emissor(SigningKeySet(rotacao.anterior)).issue(
        "usuarios", SEGREDO_ANTIGO, "autenticacao-e-acessos"
    ).token
    app.dependency_overrides[get_service_signing_key_loader] = lambda: lambda: SigningKeySet(
        rotacao.nova, token_description="token de servico"
    )

    assert rotacao.revogar(token_antigo).status_code == 401
    kids = [jwk["kid"] for jwk in rotacao.client.get(JWKS_PATH).json()["keys"]]
    assert compute_kid(rotacao.anterior.public_key()) not in kids


# --- Cenario 3.2 ---------------------------------------------------------------------


def test_Cenario32AccessTokenAnteriorATrocaContinuaAceito(auth_http_context, tmp_path: Path) -> None:
    access_kid_antes = get_signing_key_set().kid
    access_token = auth_http_context.login()["accessToken"]

    girado = load_service_signing_key_set(
        AuthSettings(
            sura_env="development",
            service_token_private_key_file=_gravar_privada(tmp_path / "nova.pem", generate_private_key()),
        ),
        access_token_keys=get_signing_key_set(),
    )
    app.dependency_overrides[get_service_signing_key_loader] = lambda: lambda: girado

    resposta = auth_http_context.Client.get(ME_PATH, headers={"Authorization": f"Bearer {access_token}"})
    kids = [jwk["kid"] for jwk in auth_http_context.Client.get(JWKS_PATH).json()["keys"]]

    assert resposta.status_code == 200
    assert get_signing_key_set().kid == access_kid_antes
    assert access_kid_antes in kids
    assert girado.kid in kids


# --- Cenario 3.3 ---------------------------------------------------------------------


def _pedir(client: TestClient, segredo: str) -> Any:
    return client.post(
        ISSUE_PATH,
        json={"serviceId": "usuarios", "serviceSecret": segredo, "audience": "arquivos"},
    )


def test_Cenario33ComDoisHashesOsDoisSegredosObtemToken(rotacao: Rotacao) -> None:
    emissor = _emissor(rotacao.girado, hashes=[_hash(SEGREDO_ANTIGO), _hash(SEGREDO_NOVO)])
    app.dependency_overrides[get_service_token_service] = lambda: emissor

    assert _pedir(rotacao.client, SEGREDO_ANTIGO).status_code == 200
    assert _pedir(rotacao.client, SEGREDO_NOVO).status_code == 200


def test_Cenario33SemOHashAntigoOSegredoAntigoERecusado(rotacao: Rotacao) -> None:
    emissor = _emissor(rotacao.girado, hashes=[_hash(SEGREDO_NOVO)])
    app.dependency_overrides[get_service_token_service] = lambda: emissor

    antigo = _pedir(rotacao.client, SEGREDO_ANTIGO)

    assert antigo.status_code == 401
    assert antigo.json()["error"]["code"] == "AUTH_SERVICE_TOKEN_FAILED"
    assert _pedir(rotacao.client, SEGREDO_NOVO).status_code == 200
