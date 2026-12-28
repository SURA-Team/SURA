"""Autenticacao do servico chamador nas operacoes internas (ADR-031; SPEC-040, T022).

No modelo de `users-api/src/users_api/api/internal_auth.py`. Fora de `local` e `test`, a
operacao interna exige em `Authorization` o token de servico emitido pela Auth API, com
`aud` igual a `notificacoes`, e so aceita os servicos listados em `x-sura-consumidor` do
contrato de Notificacoes.

O consumidor autenticado tambem limita os tipos que ele publica: cada um so publica os
modulos dele (D6). Em `local` e `test` o token nao e exigido nem lido, e o chamador fica
desconhecido: a publicacao aceita os tipos de qualquer modulo.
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

from notifications_api.api.dependencies import (
    extract_bearer_token,
    get_notifications_settings,
)
from notifications_api.application.ports.identity import (
    AccessTokenRejectedError,
    IdentityUnavailableError,
)
from notifications_api.settings import ENVS_WITHOUT_SERVICE_TOKEN, NotificationsSettings

# Identificador deste servico em `x-sura-consumidor` e no `aud` do token de servico (D1).
SERVICE_IDENTIFIER = "notificacoes"
# Copia de `x-sura-consumidor` do contrato de Notificacoes, conferida por teste de contrato.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    "publishNotifications": frozenset(
        {"usuarios", "arquivos", "chat", "gerenciamento-de-tarefas"}
    ),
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
    settings = get_notifications_settings()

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
        settings: Annotated[NotificationsSettings, Depends(get_notifications_settings)],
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
            raise IdentityUnavailableError from None

        if caller not in consumers:
            raise ServiceNotAllowedError

        return caller

    return dependency
