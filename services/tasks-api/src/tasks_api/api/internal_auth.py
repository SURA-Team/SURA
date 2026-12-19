"""Autenticacao do servico chamador nas operacoes internas (ADR-031; SPEC-030, T073).

No modelo de `notifications-api/src/notifications_api/api/internal_auth.py`. Fora de
`local` e `test`, a operacao interna exige em `Authorization` o token de servico emitido
pela Auth API, com `aud` igual ao identificador deste servico, e so aceita os servicos
listados em `x-sura-consumidor` do contrato de Gerenciamento de Tarefas. Em `local` e
`test` o token nao e exigido nem lido, e o chamador fica desconhecido.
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

from tasks_api.api.dependencies import extract_bearer_token, get_tasks_settings
from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.permission_resolver import AccessTokenRejectedError
from tasks_api.settings import ENVS_WITHOUT_SERVICE_TOKEN, TasksSettings

# Identificador deste servico no cadastro da Auth API e no `aud` do token de servico.
SERVICE_IDENTIFIER = "gerenciamento-de-tarefas"
# Copia de `x-sura-consumidor` do contrato, conferida por teste de contrato.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    "getTaskSummary": frozenset({"chat"}),
}
SERVICE_TOKEN_EXEMPT_ENVIRONMENTS = frozenset(ENVS_WITHOUT_SERVICE_TOKEN)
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
    settings = get_tasks_settings()

    return ServiceTokenVerifier(
        fetch_jwks=build_jwks_fetcher(
            settings.auth_api.base_url, settings.auth_api.timeout_seconds
        ),
        issuer=settings.jwt_issuer,
        audience=SERVICE_IDENTIFIER,
    )


def require_internal_consumer(operation_id: str) -> Callable[..., str | None]:
    """Dependencia que autentica o servico chamador e devolve o identificador dele.

    Devolve `None` em `local` e `test`, onde o token nao e exigido.
    """

    consumers = INTERNAL_OPERATION_CONSUMERS[operation_id]

    def dependency(
        settings: Annotated[TasksSettings, Depends(get_tasks_settings)],
        verifier: Annotated[ServiceTokenVerifier, Depends(get_service_token_verifier)],
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> str | None:
        if settings.sura_env in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS:
            return None

        token = extract_bearer_token(authorization)
        if token is None:
            raise AccessTokenRejectedError
        try:
            caller = verifier.verify(token)
        except ServiceTokenError:
            raise AccessTokenRejectedError from None
        except ServiceKeysUnavailableError:
            raise DependencyUnavailableError("auth-api") from None

        if caller not in consumers:
            raise ServiceNotAllowedError

        return caller

    return dependency
