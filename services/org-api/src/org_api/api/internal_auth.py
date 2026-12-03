"""Autenticacao do servico chamador nas operacoes internas do org-api (ADR-031; SPEC-013,
T055), no padrao do `users-api`.

Fora de `local` e `test`, a operacao interna exige em `Authorization` o token de servico
emitido pela Auth API e so aceita os servicos de `x-sura-consumidor` do contrato de
Estrutura Organizacional. Como manda o ADR-031, sem codigo novo no catalogo: token
ausente, invalido, expirado ou com `aud` de outro servico responde HTTP 401
`AUTH_ACCESS_TOKEN_FAILED`, e o servico fora de `x-sura-consumidor`, HTTP 403
`FORBIDDEN`. As rotas internas nunca sao expostas no API Gateway.

Nenhum servico do SURA obtem o token de servico hoje: ate a TASK-USER-034, o Servico de
Usuarios chama estas operacoes sem ele, e elas so sao alcancadas pela rede interna
(plan.md da SPEC-013, "Acompanhamento de complexidade").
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
# Copia de `x-sura-consumidor` do contrato de Estrutura Organizacional.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    "checkUserPropertyManagerChange": frozenset({"usuarios"}),
    "applyUserPropertyManagerChange": frozenset({"usuarios"}),
}
SERVICE_TOKEN_EXEMPT_ENVIRONMENTS = frozenset({"local", "test"})
# Relativo: `AUTH_API_BASE_URL` ja termina em `/api/v1`.
JWKS_PATH = ".well-known/jwks.json"


class ServiceNotAllowedError(Exception):
    """Token de servico valido, mas o servico nao consome a operacao (HTTP 403,
    `FORBIDDEN`; ADR-031)."""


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

        try:
            caller = verifier.verify(_bearer_token(authorization))
        except ServiceTokenError:
            raise AccessTokenRejectedError from None
        except ServiceKeysUnavailableError:
            raise PermissionResolutionUnavailableError from None

        if caller not in consumers:
            raise ServiceNotAllowedError

    return dependency


def _bearer_token(authorization: str | None) -> str:
    """O token depois de `Bearer`; ausente ou em outro formato, e recusado."""

    scheme, _, token = (authorization or "").strip().partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AccessTokenRejectedError

    return token.strip()
