"""Dominio do cadastro dos servicos do token de servico (SPEC-004, ADR-031).

Cobre o formato do identificador e do hash do segredo (data-model.md, `Servico
cadastrado.serviceId` e `Servico cadastrado.secretHashes`) e confere `REGISTERED_SERVICES`
contra o enum `ServiceIdentifier` do contrato de Autenticacao e Acessos, com os valores
escritos no teste, como no `users-api`.
"""

from __future__ import annotations

import hashlib

import pytest

from auth_api.domain.service_client import (
    ACCESS_TOKEN_AUDIENCE,
    MAX_SECRET_HASHES_PER_SERVICE,
    MAX_SERVICE_IDENTIFIER_LENGTH,
    REGISTERED_SERVICES,
    is_registered_service,
    is_valid_secret_hash,
    is_valid_service_identifier,
)

# Enum `ServiceIdentifier` de docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml.
CONTRACT_SERVICE_IDENTIFIERS = {
    "autenticacao-e-acessos",
    "usuarios",
    "estrutura-organizacional",
    "arquivos",
    "chat",
    "gerenciamento-de-tarefas",
    "notificacoes",
}


def test_RegisteredServicesIgualAoEnumServiceIdentifierDoContrato() -> None:
    assert set(REGISTERED_SERVICES) == CONTRACT_SERVICE_IDENTIFIERS


def test_SuraNaoEServicoCadastrado() -> None:
    # `sura` e o `aud` do access token: nenhum token de servico pode te-lo (pesquisa, R2).
    assert ACCESS_TOKEN_AUDIENCE == "sura"
    assert "sura" not in REGISTERED_SERVICES
    assert is_registered_service("sura") is False


def test_TodoServicoCadastradoTemIdentificadorValido() -> None:
    for service_id in REGISTERED_SERVICES:
        assert is_valid_service_identifier(service_id)


@pytest.mark.parametrize("service_id", ["usuarios", "a", "arquivos-2", "x" * MAX_SERVICE_IDENTIFIER_LENGTH])
def test_IdentificadorNoFormatoEAceito(service_id: str) -> None:
    assert is_valid_service_identifier(service_id) is True


@pytest.mark.parametrize(
    "service_id",
    [
        "",
        "Usuarios",
        "1usuarios",
        "-usuarios",
        "usuarios_api",
        "usuários",
        "usuarios ",
        "x" * (MAX_SERVICE_IDENTIFIER_LENGTH + 1),
    ],
)
def test_IdentificadorForaDoFormatoERecusado(service_id: str) -> None:
    assert is_valid_service_identifier(service_id) is False


def test_IdentificadorNoFormatoMasForaDoCadastroNaoECadastrado() -> None:
    assert is_valid_service_identifier("servico-desconhecido") is True
    assert is_registered_service("servico-desconhecido") is False
    assert is_registered_service("usuarios") is True


def test_HashSha256HexadecimalMinusculoEAceito() -> None:
    assert is_valid_secret_hash(hashlib.sha256(b"segredo").hexdigest()) is True


@pytest.mark.parametrize(
    "secret_hash",
    [
        "",
        hashlib.sha256(b"segredo").hexdigest().upper(),
        hashlib.sha256(b"segredo").hexdigest()[:-1],
        hashlib.sha256(b"segredo").hexdigest() + "0",
        "g" * 64,
        f" {hashlib.sha256(b'segredo').hexdigest()}",
    ],
)
def test_HashForaDoFormatoERecusado(secret_hash: str) -> None:
    assert is_valid_secret_hash(secret_hash) is False


@pytest.mark.parametrize("value", [None, 123, b"usuarios"])
def test_ValorQueNaoETextoERecusado(value: object) -> None:
    assert is_valid_service_identifier(value) is False  # type: ignore[arg-type]
    assert is_valid_secret_hash(value) is False  # type: ignore[arg-type]
    assert is_registered_service(value) is False  # type: ignore[arg-type]


def test_NoMaximoDoisHashesPorServico() -> None:
    # Dois hashes so durante a troca do segredo (pesquisa, R3).
    assert MAX_SECRET_HASHES_PER_SERVICE == 2
