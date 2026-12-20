"""Autenticacao do servico chamador nas operacoes internas (ADR-031, TASK-USER-034).

Fora de `local` e `test`, a operacao interna exige em `Authorization` o token de servico
emitido pela Auth API e so aceita os servicos listados em `x-sura-consumidor` do contrato
de Usuarios. O access token do usuario, usado pelas operacoes que conferem uma permissao
dele (`x-sura-permissao`), vem em `X-Forwarded-Authorization`.

Em `local` e `test` o token de servico nao e exigido. Enquanto os servicos chamadores nao
enviam `X-Forwarded-Authorization`, o access token do usuario continua sendo lido de
`Authorization` nesses dois ambientes, como antes do ADR-031.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Annotated, Any

import httpx
from fastapi import Depends, Header, Request
from sura_common.service_auth import (
    ServiceKeysUnavailableError,
    ServiceTokenError,
    ServiceTokenVerifier,
)

from users_api.api.dependencies import (
    PRINCIPAL_STATE,
    get_correlation_id,
    get_permission_resolver,
    get_users_settings,
    parse_bearer_token,
)
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
    PermissionResolver,
)
from users_api.domain.permissions import Principal
from users_api.settings import UsersSettings

# Identificador deste servico em `x-sura-consumidor` e no `aud` do token de servico.
SERVICE_IDENTIFIER = "usuarios"
_STRUCTURE = frozenset({"estrutura-organizacional"})
_AUTH = frozenset({"autenticacao-e-acessos"})
_FILES = frozenset({"arquivos"})
# Arquivos mostra o nome de quem enviou o arquivo (SPEC-001, T089).
_STRUCTURE_AND_FILES = frozenset({"estrutura-organizacional", "arquivos"})
_CHAT_AND_TASKS = frozenset({"chat", "gerenciamento-de-tarefas"})
# Notificacoes confere a situacao de quem recebe e o nome de quem fez a acao (SPEC-040).
_CHAT_TASKS_AND_NOTIFICATIONS = _CHAT_AND_TASKS | {"notificacoes"}
# Copia de `x-sura-consumidor` do contrato de Usuarios, conferida por teste de contrato.
# `registerPermissionCatalog` e consumida por todos os servicos do SURA.
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    "listPropertyUserLinks": _STRUCTURE,
    "countPropertyUserLinks": _STRUCTURE,
    "countSectorUserLinks": _STRUCTURE,
    "countStructureUserLinks": _STRUCTURE,
    "cancelPendingInvitations": _STRUCTURE,
    "listPropertyJobTitles": _STRUCTURE,
    "countJobTitleUserLinks": _STRUCTURE,
    "listJobTitleUserPreviews": _STRUCTURE,
    "listPropertyUserPreviews": _STRUCTURE,
    "listPropertyManagerCandidates": _STRUCTURE,
    # O Servico de Arquivos mostra o nome de quem enviou (SPEC-001, T089) e de quem recebeu
    # ou abriu o acesso (SPEC-002).
    "lookupUsersByIds": _STRUCTURE_AND_FILES,
    # O Servico de Arquivos resolve a unidade e os perfis de quem pede (SPEC-002, ADR-054).
    "getUserOfficialLink": _STRUCTURE | _FILES,
    "findUserIdentityByEmail": _AUTH,
    "getUserIdentity": _AUTH,
    "getUserAuthorization": _AUTH | _FILES,
    # Opcoes e nomes de perfil da concessao de acesso as pastas (SPEC-002).
    "listRoleDirectory": _FILES,
    # Diretorio de colaboradores do Chat (SPEC-022) e de Tarefas (SPEC-035).
    "listUserDirectory": _CHAT_AND_TASKS,
    "lookupUserDirectory": _CHAT_TASKS_AND_NOTIFICATIONS,
    # O Chat (SPEC-022, T086) e Tarefas (SPEC-035) tambem registram o proprio catalogo.
    "registerPermissionCatalog": frozenset(
        {
            "autenticacao-e-acessos",
            "usuarios",
            "estrutura-organizacional",
            "arquivos",
            "chat",
            "gerenciamento-de-tarefas",
        }
    ),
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
    settings = get_users_settings()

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
        settings: Annotated[UsersSettings, Depends(get_users_settings)],
        verifier: Annotated[ServiceTokenVerifier, Depends(get_service_token_verifier)],
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> None:
        if settings.sura_env in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS:
            return

        try:
            caller = verifier.verify(parse_bearer_token(authorization))
        except ServiceTokenError:
            raise AccessTokenRejectedError from None
        except ServiceKeysUnavailableError:
            raise PermissionResolutionUnavailableError from None

        if caller not in consumers:
            raise ServiceNotAllowedError

    return dependency


def get_internal_user_token(
    settings: Annotated[UsersSettings, Depends(get_users_settings)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    forwarded_authorization: Annotated[str | None, Header(alias=USER_TOKEN_HEADER)] = None,
) -> str:
    """Access token do usuario em nome de quem o servico chama a operacao interna."""

    if (
        forwarded_authorization is None
        and settings.sura_env in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS
    ):
        return parse_bearer_token(authorization)

    return parse_bearer_token(forwarded_authorization)


def get_internal_principal(
    request: Request,
    resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
    access_token: Annotated[str, Depends(get_internal_user_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> Principal:
    """Permissoes do usuario da chamada interna, resolvidas pela Auth API (ADR-007)."""

    principal = resolver.resolve(access_token, correlation_id)
    setattr(request.state, PRINCIPAL_STATE, principal)

    return principal
