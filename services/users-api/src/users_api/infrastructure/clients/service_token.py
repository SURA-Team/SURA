"""Token de servico do Servico de Usuarios para o Chat (ADR-031; SPEC-022, T086).

O users-api pede o token a `issueServiceToken` da Auth API, com o identificador
`usuarios` e o segredo de `SERVICE_CLIENT_SECRET`, e o `ServiceTokenProvider` do
sura-common o guarda ate pouco antes de vencer. Sem o segredo, o users-api nao envia o
token: so `local` e `test` o dispensam. O aviso ao Chat (`syncChatMember`) e as chamadas
a Estrutura Organizacional dos responsaveis de propriedade (`checkUserPropertyManagerChange`,
`applyUserPropertyManagerChange`, `lookupPropertiesByIds` e `lookupJobTitlesByIds`, SPEC-013)
usam o token (revisao do Tech Lead de 2026-12-09 no #150). O vinculo da foto de perfil
(`linkFile`, no Servico de Arquivos) tambem, desde a TASK-USER-034, e a emissao e a
revogacao da senha temporaria na Auth API (SPEC-010, D11).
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

from users_api.settings import UsersSettings

# O mesmo identificador de `SERVICE_IDENTIFIER` em `api/internal_auth.py`.
SERVICE_ID = "usuarios"
# Destino (`aud`) do aviso de situacao e lotacao.
CHAT_AUDIENCE = "chat"
# Destino (`aud`) das chamadas a Estrutura Organizacional: o `SERVICE_IDENTIFIER` do
# `org_api/api/internal_auth.py`.
ORG_AUDIENCE = "estrutura-organizacional"
# Destino (`aud`) das chamadas internas a Auth API: o `SERVICE_IDENTIFIER` do
# `auth_api/api/internal_auth.py`.
AUTH_AUDIENCE = "autenticacao-e-acessos"
# Destino (`aud`) do vinculo da foto de perfil: o `SERVICE_IDENTIFIER` do
# `files_api/api/internal_auth.py` (TASK-USER-034).
FILES_AUDIENCE = "arquivos"
# Cabecalho do token do usuario quando `Authorization` leva o token de servico: o mesmo
# `USER_TOKEN_HEADER` do files-api e de `api/internal_auth.py` (ADR-031).
USER_TOKEN_HEADER = "X-Forwarded-Authorization"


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
    settings: UsersSettings,
    transport: httpx.BaseTransport | None = None,
) -> ServiceTokenProvider | None:
    """Provedor do token de servico do users-api, ou `None` sem `SERVICE_CLIENT_SECRET`."""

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
) -> Callable[[], str | None] | None:
    """O token de `provider` para `audience`, no formato que os clientes do org-api recebem.

    Sem provedor (sem `SERVICE_CLIENT_SECRET`), `None`: o cliente chama sem o token, como
    em `local` e `test`. Se a Auth API nao emitir o token, a chamada segue sem ele, e a
    recusa do destino vira indisponibilidade no cliente (HTTP 503).
    """

    if provider is None:
        return None

    def token() -> str | None:
        try:
            return provider.token_for(audience)
        except ServiceTokenUnavailableError:
            return None

    return token
