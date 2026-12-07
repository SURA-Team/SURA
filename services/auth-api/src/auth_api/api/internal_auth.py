"""Autenticacao do servico chamador nas operacoes internas da Auth API (ADR-031, SPEC-004).

Fora de `local` e `test`, a operacao interna exige em `Authorization` o token de servico e
so aceita os servicos listados em `x-sura-consumidor` do contrato de Autenticacao e
Acessos. Mesmo desenho do `files-api` e do `users-api` (pesquisa da SPEC-004, R4), com duas
diferencas:

- as chaves vem do conjunto de chaves de servico em memoria, sem chamada HTTP a propria
  Auth API;
- as operacoes internas da Auth API nao tem usuario: `X-Forwarded-Authorization` nunca e
  lido (FR-013).

Em `local` e `test` o token de servico nao e exigido, como antes do ADR-031.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Header, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.responses import build_error_response
from sura_common.service_auth import (
    ServiceKeysUnavailableError,
    ServiceTokenError,
    ServiceTokenVerifier,
)

from auth_api.api.dependencies import (
    ServiceSigningKeyLoader,
    get_auth_settings,
    get_correlation_id,
    get_service_signing_key_loader,
)
from auth_api.application.auth_service import (
    AUTH_ACCESS_TOKEN_FAILED_CODE,
    AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
)
from auth_api.application.signing_keys import SigningKeyError, SigningKeySet
from auth_api.settings import AuthSettings

logger = logging.getLogger(__name__)

# Identificador deste servico em `x-sura-consumidor` e no `aud` do token de servico.
SERVICE_IDENTIFIER = "autenticacao-e-acessos"
# Copia de `x-sura-consumidor` do contrato de Autenticacao e Acessos, conferida por teste de
# contrato (data-model.md, `Consumidores das rotas internas`).
INTERNAL_OPERATION_CONSUMERS: dict[str, frozenset[str]] = {
    "invalidateAuthorizationCache": frozenset({"usuarios"}),
    "revokeUserSessions": frozenset({"usuarios"}),
    "issueTemporaryPassword": frozenset({"usuarios"}),
    "revokeTemporaryPassword": frozenset({"usuarios"}),
}
SERVICE_TOKEN_EXEMPT_ENVIRONMENTS = frozenset({"local", "test"})
# Marca a dependencia com a operacao que ela protege; o teste de contrato a usa para
# conferir que so as operacoes internas exigem o token de servico.
OPERATION_ID_ATTRIBUTE = "sura_internal_operation_id"

FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para realizar esta ação."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Servico temporariamente indisponivel."


class ServiceTokenRejectedError(Exception):
    """Token de servico ausente ou invalido (HTTP 401 `AUTH_ACCESS_TOKEN_FAILED`)."""


class ServiceNotAllowedError(Exception):
    """Token de servico valido, mas o servico nao consome a operacao (HTTP 403)."""


class ServiceKeysNotLoadedError(Exception):
    """O conjunto de chaves de servico nao pode ser montado (HTTP 503)."""


def build_service_token_verifier(
    settings: AuthSettings, service_signing_keys: SigningKeySet
) -> ServiceTokenVerifier:
    """Verificador com as chaves de servico em memoria (pesquisa, R4).

    Montado a cada requisicao que exige o token: a leitura das chaves e local, e o conjunto
    ja fica em cache em api/dependencies.py, inclusive na rotacao. As chaves chegam pela
    mesma dependencia de `getJwks`, para que a rotacao valha nos dois lugares.
    """

    return ServiceTokenVerifier(
        fetch_jwks=service_signing_keys.to_jwks,
        issuer=settings.jwt_issuer,
        audience=SERVICE_IDENTIFIER,
    )


def require_internal_consumer(operation_id: str) -> Callable[..., None]:
    """Dependencia que autentica o servico chamador da operacao interna informada."""

    consumers = INTERNAL_OPERATION_CONSUMERS[operation_id]

    def dependency(
        settings: Annotated[AuthSettings, Depends(get_auth_settings)],
        load_service_signing_keys: Annotated[
            ServiceSigningKeyLoader, Depends(get_service_signing_key_loader)
        ],
        correlation_id: Annotated[str, Depends(get_correlation_id)],
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> None:
        # O ambiente vem antes de tudo: em `local` e `test` as chaves nem sao carregadas.
        if settings.sura_env in SERVICE_TOKEN_EXEMPT_ENVIRONMENTS:
            return

        service_token = _extract_bearer_token(authorization)

        if service_token is None:
            _log_refusal(operation_id, "missingToken", correlation_id)
            raise ServiceTokenRejectedError

        try:
            service_signing_keys = load_service_signing_keys()
        except SigningKeyError:
            # A falha de carga e da Auth API, nao do chamador: 503, sem detalhe na resposta.
            _log_refusal(operation_id, "keysUnavailable", correlation_id)
            raise ServiceKeysNotLoadedError from None

        verifier = build_service_token_verifier(settings, service_signing_keys)

        try:
            caller = verifier.verify(service_token)
        except ServiceTokenError:
            _log_refusal(operation_id, "invalidToken", correlation_id)
            raise ServiceTokenRejectedError from None
        except ServiceKeysUnavailableError:
            _log_refusal(operation_id, "keysUnavailable", correlation_id)
            raise ServiceKeysNotLoadedError from None

        if caller not in consumers:
            _log_refusal(operation_id, "serviceNotAllowed", correlation_id, caller=caller)
            raise ServiceNotAllowedError

    setattr(dependency, OPERATION_ID_ATTRIBUTE, operation_id)

    return dependency


def service_token_rejected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    del request, exc
    return _error_response(
        status.HTTP_401_UNAUTHORIZED,
        AUTH_ACCESS_TOKEN_FAILED_CODE,
        AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
    )


def service_not_allowed_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Sem `details.requiredPermission`: nao ha permissao de usuario a informar (ADR-019,
    # secao "Detalhe do 403").
    del request, exc
    return _error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)


def service_keys_not_loaded_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    del request, exc
    return _error_response(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        SERVICE_UNAVAILABLE_CODE,
        SERVICE_UNAVAILABLE_MESSAGE,
    )


def _extract_bearer_token(authorization: str | None) -> str | None:
    if authorization is None:
        return None

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token.strip():
        return None

    return token.strip()


def _log_refusal(
    operation_id: str,
    reason: str,
    correlation_id: str | None,
    *,
    caller: str | None = None,
) -> None:
    # Nunca o token: so a operacao, o motivo e o chamador, quando conhecido (FR-012).
    extra: dict[str, Any] = {
        "operation_id": operation_id,
        "reason": reason,
        "correlation_id": correlation_id,
    }

    if caller is not None:
        extra["caller"] = caller

    logger.warning("Chamada interna recusada.", extra=extra)


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(build_error_response(code=code, message=message)),
    )
