"""Autenticacao do servico chamador nas operacoes internas do Chat (ADR-031).

Mesmo desenho do files-api. Fora de `local` e `test`, a operacao interna exige em
`Authorization` o token de servico emitido pela Auth API e so aceita os servicos listados
em `x-sura-consumidor` do contrato de Chat. Em `local` e `test` o token de servico nao e
exigido, como nas demais rotas internas, enquanto a emissao dele (SPEC-004) nao estiver na
`dev`.

`syncChatMember` nao tem usuario: o chamador e o Servico de Usuarios, dono da lotacao e
da situacao do colaborador (ADR-016). Por isso, diferente do files-api, o access token do
usuario nunca e exigido aqui.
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

from chat_api.api.dependencies import extract_bearer_token, get_chat_settings
from chat_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from chat_api.settings import ChatSettings

# Identificador deste servico em `x-sura-consumidor` e no `aud` do token de servico.
SERVICE_IDENTIFIER = "chat"
# Copia de `x-sura-consumidor` do contrato de Chat, conferida por teste de contrato.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    "syncChatMember": frozenset({"usuarios"}),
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
    settings = get_chat_settings()

    return ServiceTokenVerifier(
        fetch_jwks=build_jwks_fetcher(
            settings.auth_api.base_url, settings.auth_api.timeout_seconds
        ),
        issuer=settings.jwt_issuer,
        audience=SERVICE_IDENTIFIER,
    )


def require_internal_consumer(operation_id: str) -> Callable[..., None]:
    """Dependencia que autentica o servico chamador da operacao interna informada."""

    consumers = INTERNAL_OPERATION_CONSUMERS[operation_id]

    def dependency(
        settings: Annotated[ChatSettings, Depends(get_chat_settings)],
        verifier: Annotated[ServiceTokenVerifier, Depends(get_service_token_verifier)],
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> None:
        if settings.sura_env in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS:
            return

        _require_consumer(verifier, authorization, consumers)

    return dependency


def _require_consumer(
    verifier: ServiceTokenVerifier,
    authorization: str | None,
    consumers: frozenset[str],
) -> None:
    service_token = extract_bearer_token(authorization)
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
