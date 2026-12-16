"""Nomes de usuarios por identificador (`lookupUsersByIds`, SPEC-001, R6; ADR-031).

Operacao interna do Servico de Usuarios, sem credencial de usuario: o chamador e
Arquivos, com o token de servico para `usuarios`. Timeout, uma retentativa e circuit
breaker da secao 5.4 do HLD geral, com a correlacao da requisicao em `X-Correlation-ID`.

O nome e dado de apoio: nenhuma falha daqui sobe. O motivo vai para o log tecnico, no
evento `users_lookup_failed`, sem nome nem identificador de usuario, e a resposta sai sem
os nomes.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import httpx
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError
from sura_common.tracing import CORRELATION_ID_HEADER

from files_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from files_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    INVALID_RESPONSE,
    NETWORK_ERROR,
    SERVICE_TOKEN_UNAVAILABLE,
    DependencyFailureLog,
)
from files_api.infrastructure.clients.service_token import USERS_AUDIENCE

# Relativo: `USERS_API_BASE_URL` ja termina em `/api/v1`.
LOOKUP_PATH = "users/lookup"
# Limite de `id` por chamada no contrato de Usuarios.
LOOKUP_MAX_IDS = 100
USERS_LOOKUP_FAILED = "users_lookup_failed"


class _LookupFailedError(Exception):
    """A consulta nao trouxe nomes; o motivo ja foi para o log."""


class UsersApiLookupClient:
    """Implementa a porta `UserDirectory` sobre o Servico de Usuarios."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
        service_tokens: ServiceTokenProvider | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog(
            "users-api", event_type=USERS_LOOKUP_FAILED
        )
        self._service_tokens = service_tokens

    def names_by_id(self, user_ids: Sequence[str], correlation_id: str | None) -> dict[str, str]:
        unique_ids = list(dict.fromkeys(user_ids))
        names: dict[str, str] = {}
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            try:
                names.update(self._lookup(chunk, correlation_id))
            except _LookupFailedError:
                # As chamadas seguintes tenderiam a falhar igual, cada uma com o seu timeout.
                break

        return names

    def _lookup(self, user_ids: list[str], correlation_id: str | None) -> dict[str, str]:
        headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}
        # O token vem antes do circuit breaker: `before_call` reserva a chamada de teste do
        # circuito meio aberto, e a falha na Auth API a deixaria reservada.
        if self._service_tokens is not None:
            token = self._service_token(self._service_tokens, correlation_id)
            headers["Authorization"] = f"Bearer {token}"

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise _LookupFailedError from exc

        response = self._get_with_retry(user_ids, headers, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            if (
                response.status_code == httpx.codes.UNAUTHORIZED
                and self._service_tokens is not None
            ):
                # O token recusado sai do cache, e a proxima consulta pede outro.
                self._service_tokens.invalidate(USERS_AUDIENCE)
            self._failure_log.record(HTTP_STATUS, correlation_id, status_code=response.status_code)
            raise _LookupFailedError

        try:
            names = _parse_names(response.json())
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise _LookupFailedError from exc

        self._circuit_breaker.record_success()
        return names

    def _get_with_retry(
        self, user_ids: list[str], headers: dict[str, str], correlation_id: str | None
    ) -> httpx.Response:
        params = [("id", user_id) for user_id in user_ids]

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(LOOKUP_PATH, params=params, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise _LookupFailedError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _service_token(self, tokens: ServiceTokenProvider, correlation_id: str | None) -> str:
        try:
            return tokens.token_for(USERS_AUDIENCE, correlation_id)
        except ServiceTokenUnavailableError as exc:
            self._failure_log.record(
                SERVICE_TOKEN_UNAVAILABLE,
                correlation_id,
                status_code=exc.status_code,
                error_type=exc.error_type,
            )
            raise _LookupFailedError from exc


def _parse_names(body: Any) -> dict[str, str]:
    """So `id` e `name`; o usuario sem autocadastro concluido vem sem `name`."""

    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    names: dict[str, str] = {}
    for item in items:
        user_id, name = item["id"], item.get("name")
        if not isinstance(user_id, str) or (name is not None and not isinstance(name, str)):
            raise TypeError("Usuario em formato invalido.")
        if name:
            names[user_id] = name

    return names
