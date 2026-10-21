"""Resolucao de permissoes pela Auth API (`getCurrentUserPermissions`, ADR-007).

Mesmo desenho do org-api: timeout, retentativa so de leitura e circuit breaker (HLD
5.4), e fail closed quando a Auth API nao responde. Qualquer erro do httpx conta como
falha, para o circuito nao travar no meio aberto (revisao do SURA#49).
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
import sys
from typing import Any, NoReturn

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from users_api.domain.permissions import GrantedPermission, Principal
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

PERMISSIONS_PATH = "auth/me/permissions"
DEPENDENCY_LOGGER_NAME = "users_api.dependencies"
PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"


class AuthApiPermissionResolver:
    """Cliente HTTP sincrono da consulta de permissoes, compartilhado pelo servico."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
        logger: logging.Logger | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env
        self._logger = logger or _json_stdout_logger(DEPENDENCY_LOGGER_NAME)

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open", correlation_id)
            raise PermissionResolutionUnavailableError from exc

        response = self._get_with_retry(access_token, correlation_id)

        if response.status_code == httpx.codes.UNAUTHORIZED:
            self._circuit_breaker.record_success()
            raise AccessTokenRejectedError

        if response.status_code == httpx.codes.FORBIDDEN:
            # A Auth respondeu: nao e falha do circuito, seja qual for o motivo do 403.
            self._circuit_breaker.record_success()
            # Senha temporaria (ADR-026). Outro 403 nao pode orientar a trocar a senha.
            if _error_code(response) == PASSWORD_CHANGE_REQUIRED_CODE:
                raise PasswordChangeRequiredError
            self._log_failure("http_status", correlation_id, statusCode=response.status_code)
            raise PermissionResolutionUnavailableError

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._log_failure("http_status", correlation_id, statusCode=response.status_code)
            raise PermissionResolutionUnavailableError

        try:
            permissions = _parse_permissions(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._log_failure("invalid_response", correlation_id, errorType=type(exc).__name__)
            raise PermissionResolutionUnavailableError from exc

        self._circuit_breaker.record_success()

        return Principal(permissions=permissions, user_id=_subject_from_token(access_token))

    def _get_with_retry(self, access_token: str, correlation_id: str | None) -> httpx.Response:
        headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(PERMISSIONS_PATH, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._fail(correlation_id, "network_error", exc)
            except httpx.HTTPError as exc:
                self._fail(correlation_id, "http_error", exc)

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _fail(self, correlation_id: str | None, reason: str, exc: Exception) -> NoReturn:
        self._circuit_breaker.record_failure()
        self._log_failure(reason, correlation_id, errorType=type(exc).__name__)
        raise PermissionResolutionUnavailableError from exc

    def _log_failure(self, reason: str, correlation_id: str | None, **fields: Any) -> None:
        """Log JSON em camelCase (ADR-010), com a correlacao e sem o token."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="auth-api",
            reason=reason,
            correlationId=correlation_id,
            **fields,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))


def _error_code(response: httpx.Response) -> str | None:
    """`error.code` do corpo de erro da Auth API; nulo se o corpo nao tiver esse formato."""

    try:
        code = response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None

    return code if isinstance(code, str) else None


def _subject_from_token(access_token: str) -> str | None:
    """Le a claim `sub` do access token para a auditoria, como o org-api.

    A assinatura nao e conferida aqui: o token acabou de ser aceito pela Auth API, que
    e quem o valida. Se a leitura falhar, a auditoria registra o evento sem usuario.
    """

    parts = access_token.split(".")
    if len(parts) != 3:
        return None

    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (binascii.Error, ValueError):
        return None

    subject = claims.get("sub") if isinstance(claims, dict) else None

    return subject if isinstance(subject, str) else None


def _parse_permissions(body: Any) -> tuple[GrantedPermission, ...]:
    items = body["data"]["permissions"]
    if not isinstance(items, list):
        raise TypeError("permissions deve ser uma lista.")

    permissions: list[GrantedPermission] = []
    for item in items:
        code = item["code"]
        scope = item.get("scope")
        if not isinstance(code, str) or (scope is not None and not isinstance(scope, str)):
            raise TypeError("Permissao em formato invalido.")
        permissions.append(GrantedPermission(code=code, scope=scope))

    return tuple(permissions)


def _json_stdout_logger(name: str) -> logging.Logger:
    """Uma linha JSON por registro na saida padrao, independente do logger raiz."""

    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger
