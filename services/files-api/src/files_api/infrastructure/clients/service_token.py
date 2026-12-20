"""Token de servico de Arquivos para as rotas internas dos outros servicos (ADR-031).

Mesmo padrao do chat-api: o servico pede o token a `issueServiceToken` da Auth API, com o
identificador `arquivos` e o segredo de `SERVICE_CLIENT_SECRET`, e o
`ServiceTokenProvider` do sura-common o guarda ate pouco antes de vencer. Sem o segredo, o
token nao e enviado: so `local` e `test` o dispensam.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx
from sura_common.service_auth import (
    SERVICE_TOKEN_PATH,
    RequestServiceToken,
    ServiceTokenProvider,
    ServiceTokenUnavailableError,
)
from sura_common.tracing import CORRELATION_ID_HEADER

from files_api.settings import FilesSettings

# O mesmo identificador de `SERVICE_IDENTIFIER` em `api/internal_auth.py`.
SERVICE_ID = "arquivos"
# Destinos (`aud`) das chamadas internas do files-api: nomes, vinculo e perfis em Usuarios,
# o registro do catalogo de permissoes (TASK-USER-034) e a Estrutura (SPEC-002).
USERS_AUDIENCE = "usuarios"
ORG_AUDIENCE = "estrutura-organizacional"


def build_service_token_requester(
    base_url: str,
    timeout: float,
    transport: httpx.BaseTransport | None = None,
) -> RequestServiceToken:
    """Chamada a `issueServiceToken` em `AUTH_API_BASE_URL` + `SERVICE_TOKEN_PATH`.

    Sem retentativa: o `ServiceTokenProvider` guarda o token, e a falha vira
    indisponibilidade da dependencia que precisava dele.
    """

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
    settings: FilesSettings,
    transport: httpx.BaseTransport | None = None,
) -> ServiceTokenProvider | None:
    """Provedor do token de servico de Arquivos, ou `None` sem `SERVICE_CLIENT_SECRET`."""

    if not settings.service_client_secret:
        return None

    return ServiceTokenProvider(
        service_id=SERVICE_ID,
        service_secret=settings.service_client_secret,
        request_token=build_service_token_requester(
            settings.auth_api_base_url, settings.auth_api_timeout_seconds, transport
        ),
    )
