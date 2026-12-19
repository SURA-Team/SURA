"""Token de servico da Estrutura Organizacional para as rotas internas (ADR-031; TASK-USER-034).

O org-api pede o token a `issueServiceToken` da Auth API, com o identificador
`estrutura-organizacional` e o segredo de `SERVICE_CLIENT_SECRET`, e o
`ServiceTokenProvider` do sura-common o guarda ate pouco antes de vencer. Sem o segredo,
o org-api nao envia o token: so `local` e `test` o dispensam.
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

# O mesmo identificador de `SERVICE_IDENTIFIER` em `api/internal_auth.py`, conferido por
# teste (importa-lo daqui criaria um ciclo com `api/dependencies.py`).
SERVICE_ID = "estrutura-organizacional"
# Destino (`aud`) das rotas internas do Servico de Arquivos: o `SERVICE_IDENTIFIER` do
# `files_api/api/internal_auth.py`.
FILES_AUDIENCE = "arquivos"
# Destino (`aud`) das rotas internas do Servico de Usuarios.
USERS_AUDIENCE = "usuarios"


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
) -> Callable[[], str | None] | None:
    """O token de `provider` para `audience`, no formato que os clientes recebem.

    Sem provedor (sem `SERVICE_CLIENT_SECRET`), `None`: o cliente chama como em `local` e
    `test`. Se a Auth API nao emitir o token, a chamada segue sem ele, e a recusa do
    destino vira a falha que o cliente ja trata.
    """

    if provider is None:
        return None

    def token() -> str | None:
        try:
            return provider.token_for(audience)
        except ServiceTokenUnavailableError:
            return None

    return token


# Cabecalho do token do usuario quando `Authorization` leva o token de servico: o mesmo
# `USER_TOKEN_HEADER` do files-api e do users-api (ADR-031).
USER_TOKEN_HEADER = "X-Forwarded-Authorization"


def internal_call_headers(
    user_access_token: str | None,
    service_token: Callable[[], str | None] | None,
) -> dict[str, str]:
    """`Authorization` de uma chamada a rota interna de outro servico.

    Com o token de servico, ele vai em `Authorization` e o do usuario, quando ha, em
    `X-Forwarded-Authorization`. Sem ele (`local` e `test`, ou a Auth API fora), o token do
    usuario segue em `Authorization`, como antes da TASK-USER-034.
    """

    token = service_token() if service_token is not None else None
    if token:
        headers = {"Authorization": f"Bearer {token}"}
        if user_access_token:
            headers[USER_TOKEN_HEADER] = f"Bearer {user_access_token}"
        return headers

    return {"Authorization": f"Bearer {user_access_token}"} if user_access_token else {}
