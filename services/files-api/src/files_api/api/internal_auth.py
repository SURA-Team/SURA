"""Autenticacao do servico chamador nas operacoes internas (ADR-031, TASK-USER-034).

Fora de `local` e `test`, a operacao interna exige em `Authorization` o token de servico
emitido pela Auth API e so aceita os servicos listados em `x-sura-consumidor` do contrato
de Arquivos. O access token do usuario e opcional e vem em `X-Forwarded-Authorization`;
quando vem, e validado como qualquer access token.

Em `local` e `test` o token de servico nao e exigido. Enquanto os servicos chamadores nao
enviam `X-Forwarded-Authorization`, o access token do usuario continua sendo lido de
`Authorization` nesses dois ambientes, como antes do ADR-031. A chamada sem nenhum token
nesses dois ambientes e a chamada interna sem usuario, e passa (SPEC-029).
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

from files_api.api.dependencies import (
    extract_bearer_token,
    get_correlation_id,
    get_files_settings,
    get_permission_resolver,
)
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
    PermissionResolver,
)
from files_api.settings import FilesSettings

# Identificador deste servico em `x-sura-consumidor` e no `aud` do token de servico.
SERVICE_IDENTIFIER = "arquivos"
# Copia de `x-sura-consumidor` do contrato de Arquivos, conferida por teste de contrato.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    # O Chat (SPEC-022, T086) e Tarefas (SPEC-035, T050) leem a foto de perfil dos colegas,
    # e Usuarios, a situacao da verificacao da propria foto de perfil (SPEC-017, T081).
    "issueFileReadUrl": frozenset(
        {"estrutura-organizacional", "chat", "gerenciamento-de-tarefas", "usuarios"}
    ),
    # O Chat vincula e desvincula o anexo da mensagem e consulta o resumo do arquivo
    # antes de aceita-lo (SPEC-029, R10).
    "linkFile": frozenset({"estrutura-organizacional", "usuarios", "chat"}),
    "unlinkFile": frozenset({"estrutura-organizacional", "usuarios", "chat"}),
    "getFileSummary": frozenset({"chat"}),
}
SERVICE_TOKEN_EXEMPT_ENVIRONMENTS = frozenset({"local", "test"})
USER_TOKEN_HEADER = "X-Forwarded-Authorization"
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
    settings = get_files_settings()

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
        settings: Annotated[FilesSettings, Depends(get_files_settings)],
        verifier: Annotated[ServiceTokenVerifier, Depends(get_service_token_verifier)],
        resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
        correlation_id: Annotated[str, Depends(get_correlation_id)],
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
        forwarded_authorization: Annotated[str | None, Header(alias=USER_TOKEN_HEADER)] = None,
    ) -> None:
        service_token_required = settings.sura_env not in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS

        if service_token_required:
            _require_consumer(verifier, authorization, consumers)
            user_authorization = forwarded_authorization
            if user_authorization is None:
                # Ha chamadas internas sem usuario (ADR-031).
                return
        else:
            user_authorization = (
                forwarded_authorization if forwarded_authorization is not None else authorization
            )
            if user_authorization is None:
                # Sem token de servico nesses ambientes, a chamada interna sem usuario
                # (rotina de fundo, como a verificacao e o expurgo dos anexos do Chat,
                # SPEC-029) chega sem cabecalho nenhum, como fora deles ela chega so com
                # o token de servico. O token presente continua validado.
                return

        user_token = extract_bearer_token(user_authorization)
        if user_token is None:
            raise AccessTokenRejectedError

        resolver.resolve(user_token, correlation_id)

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
