"""Identidade de quem chama as operacoes publicas, pela Auth API (SPEC-040, T021; D2).

No modelo de `tasks-api/.../auth_api_permission_resolver.py`: o access token e validado
pela Auth API em `getCurrentUserPermissions` (`auth/me/permissions`), como no Chat, e o
usuario vem da claim `sub`. As permissoes devolvidas nao sao usadas: as operacoes
publicas exigem so a autenticacao (D2).

Timeout, retentativa e circuit breaker da secao 5.4 do HLD geral. A base
`AUTH_API_BASE_URL` ja inclui `/api/v1`. Falha que nao seja recusa do token e fail
closed: HTTP 503.
"""

from __future__ import annotations

import base64
import binascii
import json

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from notifications_api.application.ports.identity import (
    AccessTokenRejectedError,
    IdentityUnavailableError,
    PasswordChangeRequiredError,
)
from notifications_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from notifications_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    MISSING_SUBJECT,
    NETWORK_ERROR,
    DependencyFailureLog,
)

PERMISSIONS_PATH = "auth/me/permissions"


class AuthApiIdentity:
    """Cliente HTTP sincrono que confere o access token na Auth API."""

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

    def authenticate(self, access_token: str, correlation_id: str | None) -> str:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise IdentityUnavailableError from exc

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
            raise IdentityUnavailableError

        self._circuit_breaker.record_success()

        user_id = _subject_from_token(access_token)
        if user_id is None:
            # Sem `sub`, o servico nao sabe de quem sao os avisos: recusa (fail closed),
            # como o Chat e o tasks-api.
            self._failure_log.record(MISSING_SUBJECT, correlation_id)
            raise AccessTokenRejectedError

        return user_id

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
                raise IdentityUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


def _subject_from_token(access_token: str) -> str | None:
    """Le a claim `sub` do access token.

    A assinatura nao e conferida aqui: o token acabou de ser aceito pela Auth API, que e
    quem o valida.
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

    return subject if isinstance(subject, str) and subject else None
