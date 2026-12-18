"""Cadastro dos servicos que pedem o token de servico (SPEC-004, ADR-031).

Os identificadores cadastrados ficam no codigo, iguais ao enum `ServiceIdentifier` do
contrato de Autenticacao e Acessos; um teste confere os dois (pesquisa, R3). Os hashes dos
segredos vem da configuracao e sao conferidos pelo formato destas funcoes puras
(data-model.md, `Servico cadastrado.serviceId` e `Servico cadastrado.secretHashes`).
"""

from __future__ import annotations

import re

# `aud` do access token. Nunca e servico cadastrado, para que nenhum token de servico tenha
# o `aud` do access token (pesquisa, R2).
ACCESS_TOKEN_AUDIENCE = "sura"

# Identificador da propria Auth API quando ela chama as rotas internas de outro servico,
# com o token que ela mesma assina (DEC-118 q1; TASK-USER-034).
AUTH_SERVICE_ID = "autenticacao-e-acessos"

# Enum `ServiceIdentifier` do contrato. Um servico novo entra aqui no mesmo PR que o
# acrescenta ao contrato.
REGISTERED_SERVICES = frozenset(
    {
        AUTH_SERVICE_ID,
        "usuarios",
        "estrutura-organizacional",
        "arquivos",
        # Servico de Chat (SPEC-022, T086, DEC-032 q1).
        "chat",
        # Servico de Gerenciamento de Tarefas (SPEC-035, revisao do PR #177, bloqueio 2).
        "gerenciamento-de-tarefas",
        # Servico de Notificacoes (SPEC-040, D1).
        "notificacoes",
    }
)

MAX_SERVICE_IDENTIFIER_LENGTH = 64
# Dois hashes so durante a troca do segredo (pesquisa, R3).
MAX_SECRET_HASHES_PER_SERVICE = 2

_SERVICE_IDENTIFIER_PATTERN = re.compile(r"[a-z][a-z0-9-]*")
# SHA-256 do segredo em hexadecimal minusculo.
_SECRET_HASH_PATTERN = re.compile(r"[0-9a-f]{64}")


def is_valid_service_identifier(value: str) -> bool:
    """Formato do contrato: `^[a-z][a-z0-9-]*$`, ate 64 caracteres."""

    return (
        isinstance(value, str)
        and len(value) <= MAX_SERVICE_IDENTIFIER_LENGTH
        and _SERVICE_IDENTIFIER_PATTERN.fullmatch(value) is not None
    )


def is_registered_service(value: str) -> bool:
    """Se o identificador esta no cadastro (`REGISTERED_SERVICES`)."""

    return isinstance(value, str) and value in REGISTERED_SERVICES


def is_valid_secret_hash(value: str) -> bool:
    """Formato do hash guardado: 64 caracteres hexadecimais minusculos."""

    return isinstance(value, str) and _SECRET_HASH_PATTERN.fullmatch(value) is not None
