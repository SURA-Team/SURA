"""Invalidacao do cache de autorizacao pela Auth API (`invalidateAuthorizationCache`, ADR-030).

Operacao idempotente: queda de conexao e HTTP 5xx sao repetidos ate `max_retries`. Sem a
confirmacao (HTTP 204), a mudanca nao e concluida. A autenticacao entre servicos esta
PENDENTE e depende de ADR proprio.
"""

from __future__ import annotations

import logging

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.errors import AuthorizationCacheUnavailableError

logger = logging.getLogger(__name__)

INVALIDATIONS_PATH = "auth/authorization-cache/invalidations"


class AuthApiAuthorizationCacheInvalidator:
    def __init__(self, client: httpx.Client, max_retries: int = 1) -> None:
        self._client = client
        self._max_retries = max_retries

    def invalidate_all(self, correlation_id: str | None) -> None:
        headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.post(
                    INVALIDATIONS_PATH, json={"all": True}, headers=headers
                )
            except httpx.HTTPError as exc:
                reason = type(exc).__name__
            else:
                if response.status_code == httpx.codes.NO_CONTENT:
                    return
                reason = f"http_{response.status_code}"
                if response.status_code < 500:
                    break

            logger.warning(
                "Invalidacao do cache de autorizacao falhou",
                extra={"reason": reason, "attempt": attempt + 1, "correlationId": correlation_id},
            )

        raise AuthorizationCacheUnavailableError
