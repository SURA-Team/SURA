"""Autenticacao do servico chamador nas operacoes internas (ADR-031; SPEC-013 e SPEC-022).

Fora de `local` e `test`, a operacao interna exige em `Authorization` o token de servico
emitido pela Auth API e so aceita os servicos listados em `x-sura-consumidor` do contrato
de Estrutura Organizacional. Em `local` e `test` o token de servico nao e exigido, como no
`files-api` e no `users-api`.

As operacoes protegidas aqui nao exigem credencial de usuario (`x-sura-permissao` do
contrato): o token de servico e a unica credencial conferida.

O Servico de Usuarios chama com o token as operacoes de responsaveis da SPEC-013 e os
`lookup*ByIds`, desde a revisao do Tech Lead de 2026-12-09 no #150: ele ja obtem o token
desde a SPEC-022 (T086). A lacuna que sobra e a do org-api para o users-api
(`lookupUsersByIds` e `listPropertyManagerCandidates`), ate a TASK-USER-034 (plan.md da
SPEC-013, "Acompanhamento de complexidade").
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Annotated, Any

import httpx
from fastapi import Depends, Header
from sura_common.service_auth import (
    ServiceKeysUnavailableError,
    ServiceTokenError,
    ServiceTokenVerifier,
)

from org_api.api.dependencies import get_org_settings
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from org_api.settings import OrgSettings

# Identificador deste servico em `x-sura-consumidor` e no `aud` do token de servico.
SERVICE_IDENTIFIER = "estrutura-organizacional"
_CHAT = frozenset({"chat"})
_USERS = frozenset({"usuarios"})
_FILES = frozenset({"arquivos"})
_TASKS = frozenset({"gerenciamento-de-tarefas"})
# Copia de `x-sura-consumidor` do contrato de Estrutura Organizacional, so das operacoes
# protegidas por esta dependencia; conferida por teste de contrato.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    # O Servico de Usuarios mostra o cargo e a propriedade de cada responsavel que fica no
    # 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` (SPEC-013, research D10). O Servico de Arquivos
    # consulta o tipo da propriedade de quem cria a pasta (SPEC-002, ADR-054, item 2).
    "lookupPropertiesByIds": _CHAT | _USERS | _FILES,
    # Tarefas mostra o cargo na escolha do responsavel (SPEC-035, ADR-047).
    "lookupJobTitlesByIds": _CHAT | _USERS | _TASKS,
    "checkUserPropertyManagerChange": _USERS,
    "applyUserPropertyManagerChange": _USERS,
    # Troca automatica do responsavel inativado (SPEC-035, D11, ADR-046).
    "resolveOrganizationalManager": _TASKS,
    # Opcoes do filtro, do convite e da transferencia (SPEC-019, D4).
    "getActiveStructureTree": _USERS,
    # Unidades do gestor, para o Painel da equipe (SPEC-038, D2, ADR-061).
    "getOrganizationalManagerUnits": _TASKS,
    # Acesso as pastas: responsaveis da unidade e lista de unidades (SPEC-002, ADR-054).
    "getUserManagedUnits": _FILES,
    "getUnitManagers": _FILES,
    "listPropertyDirectory": _FILES,
}
SERVICE_TOKEN_EXEMPT_ENVIRONMENTS = frozenset({"local", "test"})
# Relativo: `AUTH_API_BASE_URL` ja termina em `/api/v1`.
JWKS_PATH = ".well-known/jwks.json"


class ServiceNotAllowedError(Exception):
    """Token de servico valido, mas o servico nao consome a operacao (HTTP 403)."""


def build_jwks_fetcher(
    base_url: str,
    timeout: float,
    transport: httpx.BaseTransport | None = None,
) -> Callable[[], Any]:
    """Leitor do JWK Set da Auth API, em `AUTH_API_BASE_URL` + `JWKS_PATH`."""

    client = httpx.Client(base_url=base_url, timeout=timeout, transport=transport)

    def fetch_jwks() -> Any:
        response = client.get(JWKS_PATH)
        response.raise_for_status()

        return response.json()

    return fetch_jwks


@lru_cache
def get_service_token_verifier() -> ServiceTokenVerifier:
    settings = get_org_settings()

    return ServiceTokenVerifier(
        fetch_jwks=build_jwks_fetcher(
            settings.auth_api_base_url, settings.auth_api_timeout_seconds
        ),
        issuer=settings.jwt_issuer,
        audience=SERVICE_IDENTIFIER,
    )


def require_internal_consumer(operation_id: str) -> Callable[..., None]:
    """Dependencia que autentica o servico chamador da operacao interna informada."""

    consumers = INTERNAL_OPERATION_CONSUMERS[operation_id]

    def dependency(
        settings: Annotated[OrgSettings, Depends(get_org_settings)],
        verifier: Annotated[ServiceTokenVerifier, Depends(get_service_token_verifier)],
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> None:
        if settings.sura_env in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS:
            return

        service_token = _extract_bearer_token(authorization)
        if service_token is None:
            raise AccessTokenRejectedError

        try:
            caller = verifier.verify(service_token)
        except ServiceTokenError:
            raise AccessTokenRejectedError from None
        except ServiceKeysUnavailableError:
            raise PermissionResolutionUnavailableError from None

        if caller not in consumers:
            raise ServiceNotAllowedError

    return dependency


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
