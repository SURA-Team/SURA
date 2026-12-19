"""Consultas da Auth API ao Servico de Usuarios (TASK-AUTH-029, TASK-AUTH-018, ADR-025).

`findUserIdentityByEmail`, `getUserIdentity` e `getUserAuthorization` do contrato de
Usuarios, com timeout, retentativa so de leitura e circuit breaker (HLD 5.4). A
retentativa cobre queda de conexao e HTTP 5xx; um timeout nao e repetido, para a consulta
terminar no tempo configurado.

As tres consultas levam em `Authorization` o token de servico de `autenticacao-e-acessos`,
que a propria Auth API assina (ADR-031; DEC-118 q1; TASK-USER-034). Um HTTP 401 descarta o
token e repete a consulta uma vez, com um token novo.
"""

from __future__ import annotations

import logging
from typing import Any, Protocol
from urllib.parse import quote

import httpx
from sura_common.service_auth import ServiceTokenUnavailableError
from sura_common.tracing import CORRELATION_ID_HEADER

from auth_api.application.ports.authorization import (
    PERMISSION_SCOPES,
    AuthorizationSourceUnavailableError,
    Permission,
    UserAuthorization,
    UserNotAuthorizableError,
)
from auth_api.application.ports.user_directory import (
    UserDirectoryUnavailableError,
    UserIdentity,
)
from auth_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from auth_api.settings import AuthSettings

logger = logging.getLogger(__name__)

IDENTITY_BY_EMAIL_PATH = "users/identity"
IDENTITY_BY_ID_PATH = "users/{user_id}/identity"
AUTHORIZATION_PATH = "users/{user_id}/authorization"
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"
USER_INVALID_STATE_CODE = "USER_INVALID_STATE"
# Destino (`aud`) do token de servico: o identificador do Servico de Usuarios.
USERS_AUDIENCE = "usuarios"


class ServiceTokens(Protocol):
    """Fonte do token de servico: `OwnServiceTokenProvider` na Auth API."""

    def token_for(self, audience: str, correlation_id: str | None = None) -> str: ...

    def invalidate(self, audience: str) -> None: ...


class UsersApiUserDirectory:
    """Cliente HTTP sincrono das consultas de identidade, compartilhado pelo servico.

    O circuit breaker e unico para as duas consultas: depois das falhas seguidas, o
    Servico de Usuarios deixa de ser chamado ate o fim do intervalo de reabertura.
    """

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        service_tokens: ServiceTokens | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._service_tokens = service_tokens

    def find_by_email(
        self,
        email: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None:
        """Localiza o usuario pelo e-mail, ja em minusculas (contrato de Usuarios)."""

        return self._lookup(IDENTITY_BY_EMAIL_PATH, {"email": email}, correlation_id)

    def get_by_id(
        self,
        user_id: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None:
        path = IDENTITY_BY_ID_PATH.format(user_id=quote(user_id, safe=""))

        return self._lookup(path, None, correlation_id)

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        """`getUserAuthorization`: perfis e permissoes do usuario (TASK-AUTH-018, ADR-007).

        Com o token de servico, o access token do usuario nao sai da Auth API: a rota nao o
        usa (contrato de Usuarios). Sem ele, so nos testes que montam o cliente assim, o
        token do usuario vai em `Authorization`, como antes do ADR-031.
        """

        path = AUTHORIZATION_PATH.format(user_id=quote(user_id, safe=""))

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            _log_failure("circuit_open", correlation_id)
            raise AuthorizationSourceUnavailableError from exc

        try:
            response = self._get_with_retry(path, None, correlation_id, access_token)
        except UserDirectoryUnavailableError as exc:
            raise AuthorizationSourceUnavailableError from exc

        error_code = _error_code(response)

        if (response.status_code, error_code) in {
            (httpx.codes.NOT_FOUND, USER_NOT_FOUND_CODE),
            (httpx.codes.CONFLICT, USER_INVALID_STATE_CODE),
        }:
            # O servico respondeu: o usuario nao existe ou nao tem acesso, nao e indisponibilidade.
            self._circuit_breaker.record_success()
            raise UserNotAuthorizableError

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            _log_failure("http_status", correlation_id, status_code=response.status_code)
            raise AuthorizationSourceUnavailableError

        try:
            authorization = _parse_authorization(response.json(), user_id)
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            _log_failure("invalid_response", correlation_id, error_type=type(exc).__name__)
            raise AuthorizationSourceUnavailableError from exc

        self._circuit_breaker.record_success()

        return authorization

    def _lookup(
        self,
        path: str,
        params: dict[str, str] | None,
        correlation_id: str | None,
    ) -> UserIdentity | None:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            _log_failure("circuit_open", correlation_id)
            raise UserDirectoryUnavailableError from exc

        response = self._get_with_retry(path, params, correlation_id)

        if response.status_code == httpx.codes.NOT_FOUND and _is_user_not_found(response):
            self._circuit_breaker.record_success()
            return None

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta: nao e falha de disponibilidade.
                self._circuit_breaker.record_success()
            _log_failure("http_status", correlation_id, status_code=response.status_code)
            raise UserDirectoryUnavailableError

        try:
            identity = _parse_identity(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            _log_failure("invalid_response", correlation_id, error_type=type(exc).__name__)
            raise UserDirectoryUnavailableError from exc

        self._circuit_breaker.record_success()

        return identity

    def _get_with_retry(
        self,
        path: str,
        params: dict[str, str] | None,
        correlation_id: str | None,
        access_token: str | None = None,
    ) -> httpx.Response:
        headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}

        tokens = self._service_tokens

        if tokens is not None:
            headers["Authorization"] = f"Bearer {_service_token(tokens, correlation_id)}"
        elif access_token:
            headers["Authorization"] = f"Bearer {access_token}"

        response = self._send_with_retry(path, params, headers, correlation_id)

        if response.status_code == httpx.codes.UNAUTHORIZED and tokens is not None:
            # Token vencido, de chave trocada ou recusado: um novo, e uma tentativa so.
            tokens.invalidate(USERS_AUDIENCE)
            headers["Authorization"] = f"Bearer {_service_token(tokens, correlation_id)}"
            response = self._send_with_retry(path, params, headers, correlation_id)

        return response

    def _send_with_retry(
        self,
        path: str,
        params: dict[str, str] | None,
        headers: dict[str, str],
        correlation_id: str | None,
    ) -> httpx.Response:
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, params=params, headers=headers)
            except httpx.TimeoutException as exc:
                # Nao repete: a consulta termina no tempo configurado.
                self._circuit_breaker.record_failure()
                _log_failure("timeout", correlation_id)
                raise UserDirectoryUnavailableError from exc
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                _log_failure("network_error", correlation_id, error_type=type(exc).__name__)
                raise UserDirectoryUnavailableError from exc
            except httpx.HTTPError as exc:
                # Qualquer outro erro do httpx conta como falha, para o circuito nao travar.
                self._circuit_breaker.record_failure()
                _log_failure("http_error", correlation_id, error_type=type(exc).__name__)
                raise UserDirectoryUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


def build_users_api_user_directory(
    settings: AuthSettings,
    *,
    service_tokens: ServiceTokens | None = None,
) -> UsersApiUserDirectory:
    """Monta o cliente a partir de USERS_API_* (TASK-AUTH-029), com o token de servico."""

    return UsersApiUserDirectory(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.users_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
        ),
        max_retries=settings.users_api_max_retries,
        service_tokens=service_tokens,
    )


def _service_token(tokens: ServiceTokens, correlation_id: str | None) -> str:
    """Token de servico para Usuarios; a falha vira indisponibilidade, sem chamar o servico."""

    try:
        return tokens.token_for(USERS_AUDIENCE, correlation_id)
    except ServiceTokenUnavailableError as exc:
        _log_failure("service_token_unavailable", correlation_id, error_type=exc.error_type)
        raise UserDirectoryUnavailableError from exc


def _is_user_not_found(response: httpx.Response) -> bool:
    """So o USER_NOT_FOUND do contrato vale como ausencia; outro 404 e falha de configuracao."""

    return _error_code(response) == USER_NOT_FOUND_CODE


def _error_code(response: httpx.Response) -> str | None:
    """Codigo do envelope de erro, ou None quando a resposta nao tem esse formato."""

    try:
        code = response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None

    return code if isinstance(code, str) else None


def _parse_authorization(body: Any, user_id: str) -> UserAuthorization:
    """Le `UserAuthorizationEnvelope`; qualquer desvio do contrato e resposta invalida."""

    data = body["data"]

    if data["userId"] != user_id:
        raise ValueError("A autorizacao devolvida e de outro usuario.")

    roles = data["roles"]

    if not isinstance(roles, list) or not roles:
        raise TypeError("roles deve ser uma lista nao vazia.")

    if not all(isinstance(role, str) and role for role in roles):
        raise TypeError("Codigo de perfil em formato invalido.")

    items = data["permissions"]

    if not isinstance(items, list):
        raise TypeError("permissions deve ser uma lista.")

    permissions: list[Permission] = []

    for item in items:
        if not isinstance(item, dict):
            raise TypeError("Permissao em formato invalido.")

        code = item["code"]
        scope = item.get("scope")

        if not isinstance(code, str) or not code:
            raise TypeError("Codigo de permissao em formato invalido.")

        if scope is not None and scope not in PERMISSION_SCOPES:
            raise ValueError("scope fora do vocabulario do ADR-007.")

        permissions.append(Permission(code=code, scope=scope))

    return UserAuthorization(user_id=user_id, roles=tuple(roles), permissions=tuple(permissions))


def _parse_identity(body: Any) -> UserIdentity:
    data = body["data"]
    values = (data["id"], data["email"], data["status"])

    if not all(isinstance(value, str) and value for value in values):
        raise TypeError("Identidade em formato invalido.")

    return UserIdentity(user_id=values[0], email=values[1], status=values[2])


def _log_failure(event: str, correlation_id: str | None, **fields: Any) -> None:
    """Registra a falha sem e-mail, identificador do usuario ou corpo da resposta."""

    logger.warning(
        "Falha na consulta ao Servico de Usuarios: event=%s correlation_id=%s %s",
        event,
        correlation_id,
        fields,
        extra={"event": event, "correlation_id": correlation_id, **fields},
    )
