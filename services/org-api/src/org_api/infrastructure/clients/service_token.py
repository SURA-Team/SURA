"""Token de servico de Estrutura Organizacional para o Servico de Usuarios (ADR-031; SPEC-010, D11).

O org-api pede o token a `issueServiceToken` da Auth API, com o identificador
`estrutura-organizacional` e o segredo de `SERVICE_CLIENT_SECRET`, e o `ServiceTokenProvider`
do sura-common o guarda ate pouco antes de vencer. Com ele, a chamada leva o token de servico
em `Authorization` e o access token do usuario em `X-Forwarded-Authorization`. Sem o segredo,
o access token continua em `Authorization`, o que so `local` e `test` aceitam.

Usam o token as consultas do `UsersApiLinkCountClient` e os clientes da SPEC-010. O vinculo
oficial, os candidatos a responsavel e a consulta de usuarios continuam com a TASK-USER-034.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

import httpx
from sura_common.service_auth import (
    SERVICE_TOKEN_PATH,
    RequestServiceToken,
    ServiceTokenProvider,
    ServiceTokenUnavailableError,
)
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.settings import OrgSettings

# O mesmo identificador de `SERVICE_IDENTIFIER` em `api/internal_auth.py`.
SERVICE_ID = "estrutura-organizacional"
# Destino (`aud`) das chamadas ao Servico de Usuarios: o `SERVICE_IDENTIFIER` do
# `users_api/api/internal_auth.py`.
USERS_AUDIENCE = "usuarios"
USER_TOKEN_HEADER = "X-Forwarded-Authorization"

ServiceTokenSource = Callable[[], str | None]


def build_service_token_requester(
    base_url: str,
    timeout: float,
    transport: httpx.BaseTransport | None = None,
) -> RequestServiceToken:
    """Chamada a `issueServiceToken` em `AUTH_API_BASE_URL` + `SERVICE_TOKEN_PATH`."""

    client = httpx.Client(base_url=base_url, timeout=timeout, transport=transport)

    def request_token(body: Mapping[str, str], correlation_id: str | None) -> Any:
        headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}
        try:
            response = client.post(SERVICE_TOKEN_PATH, json=dict(body), headers=headers)
        except httpx.HTTPError as exc:
            raise ServiceTokenUnavailableError(error_type=type(exc).__name__) from None

        if response.status_code != httpx.codes.OK:
            raise ServiceTokenUnavailableError(status_code=response.status_code)

        try:
            return response.json()
        except ValueError:
            raise ServiceTokenUnavailableError(error_type="InvalidResponse") from None

    return request_token


def build_service_token_provider(
    settings: OrgSettings,
    transport: httpx.BaseTransport | None = None,
) -> ServiceTokenProvider | None:
    """Provedor do token de servico do org-api, ou `None` sem `SERVICE_CLIENT_SECRET`."""

    if not settings.service_client_secret:
        return None

    return ServiceTokenProvider(
        service_id=SERVICE_ID,
        service_secret=settings.service_client_secret,
        request_token=build_service_token_requester(
            settings.auth_api_base_url, settings.auth_api_timeout_seconds, transport
        ),
    )


def service_token_for(
    provider: ServiceTokenProvider | None, audience: str
) -> ServiceTokenSource | None:
    """O token de `provider` para `audience`, no formato que os clientes recebem.

    Se a Auth API nao emitir o token, a chamada segue sem ele, e a recusa do Servico de
    Usuarios vira indisponibilidade no cliente (HTTP 503).
    """

    if provider is None:
        return None

    def token() -> str | None:
        try:
            return provider.token_for(audience)
        except ServiceTokenUnavailableError:
            return None

    return token


def users_api_headers(
    access_token: str,
    correlation_id: str | None,
    service_token: ServiceTokenSource | None,
) -> dict[str, str]:
    """Cabecalhos de uma chamada interna ao Servico de Usuarios, em nome do usuario."""

    token = service_token() if service_token is not None else None
    headers = (
        {"Authorization": f"Bearer {token}", USER_TOKEN_HEADER: f"Bearer {access_token}"}
        if token
        else {"Authorization": f"Bearer {access_token}"}
    )
    if correlation_id:
        headers[CORRELATION_ID_HEADER] = correlation_id

    return headers
