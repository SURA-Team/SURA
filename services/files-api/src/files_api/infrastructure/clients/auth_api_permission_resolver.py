"""Resolucao de permissoes pela Auth API (`getCurrentUserPermissions`, ADR-007).

Timeout, retentativa e circuit breaker da secao 5.4 do HLD geral. A base
`AUTH_API_BASE_URL` ja inclui `/api/v1`. Falha que nao seja recusa do token e fail closed.
"""

from __future__ import annotations

import base64
import binascii
import json
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from files_api.domain.permissions import GrantedPermission, Principal
from files_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from files_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    INVALID_RESPONSE,
    MISSING_SUBJECT,
    NETWORK_ERROR,
    DependencyFailureLog,
)

PERMISSIONS_PATH = "auth/me/permissions"


class AuthApiPermissionResolver:
    """Cliente HTTP sincrono da consulta de permissoes da Auth API."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog("auth-api")

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise PermissionResolutionUnavailableError from exc

        response = self._get_with_retry(access_token, correlation_id)

        if response.status_code == httpx.codes.UNAUTHORIZED:
            self._circuit_breaker.record_success()
            raise AccessTokenRejectedError

        if response.status_code == httpx.codes.FORBIDDEN:
            # Senha temporaria (ADR-026): a Auth respondeu, nao e indisponibilidade.
            self._circuit_breaker.record_success()
            raise PasswordChangeRequiredError

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise PermissionResolutionUnavailableError

        try:
            permissions = _parse_permissions(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise PermissionResolutionUnavailableError from exc

        self._circuit_breaker.record_success()

        user_id = _subject_from_token(access_token)
        if user_id is None:
            # A auditoria sai sem usuario; o caso fica no log tecnico. Recusar a
            # operacao (fail closed) fica para quando a Auth API real existir.
            self._failure_log.record(MISSING_SUBJECT, correlation_id)

        return Principal(user_id=user_id, permissions=permissions)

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
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise PermissionResolutionUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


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


def _subject_from_token(access_token: str) -> str | None:
    """Le a claim `sub` do access token para a auditoria.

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
