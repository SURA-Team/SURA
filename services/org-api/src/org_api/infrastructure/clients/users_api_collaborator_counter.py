"""Contagem de colaboradores pelo `countPropertyUserLinks` do Servico de Usuarios (ADR-016).

Ate 100 propriedades por chamada, com timeout, retentativa e circuit breaker (HLD 5.4).
Repassa o token do usuario enquanto a autenticacao entre servicos esta PENDENTE.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from org_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    INVALID_RESPONSE,
    NETWORK_ERROR,
    DependencyFailureLog,
)

LINK_COUNTS_PATH = "users/link-counts"
MAX_PROPERTY_IDS_PER_CALL = 100


class UsersApiLinkCountClient:
    """Cliente HTTP sincrono de `countPropertyUserLinks`, compartilhado pelo servico.

    O circuit breaker e unico para todas as requisicoes: depois das falhas seguidas, o
    Servico de Usuarios deixa de ser chamado ate o fim do intervalo de reabertura.
    """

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
        self._failure_log = failure_log or DependencyFailureLog("users-api")

    def for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiCollaboratorCounter:
        """Contador ligado ao token e a correlacao da requisicao em andamento."""

        return UsersApiCollaboratorCounter(self, access_token, correlation_id)

    def count(
        self,
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, int]:
        unique_ids = list(dict.fromkeys(property_ids))
        counts: dict[str, int] = {}

        for start in range(0, len(unique_ids), MAX_PROPERTY_IDS_PER_CALL):
            chunk = unique_ids[start : start + MAX_PROPERTY_IDS_PER_CALL]
            counts.update(self._count_chunk(chunk, access_token, correlation_id))

        return counts

    def _count_chunk(
        self,
        property_ids: list[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, int]:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise CollaboratorCountUnavailableError from exc

        response = self._get_with_retry(property_ids, access_token, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta (token, permissao ou
                # parametro): a contagem nao sai, sem contar falha de disponibilidade.
                self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise CollaboratorCountUnavailableError

        try:
            counts = _parse_counts(response.json(), property_ids)
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise CollaboratorCountUnavailableError from exc

        self._circuit_breaker.record_success()

        return counts

    def _get_with_retry(
        self,
        property_ids: list[str],
        access_token: str,
        correlation_id: str | None,
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        params = [("propertyId", property_id) for property_id in property_ids]

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(LINK_COUNTS_PATH, params=params, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise CollaboratorCountUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class UsersApiCollaboratorCounter:
    """Implementa o port CollaboratorCounter para uma requisicao."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def count_active_collaborators(self, property_ids: Sequence[str]) -> Mapping[str, int]:
        if not property_ids:
            return {}

        return self._client.count(property_ids, self._access_token, self._correlation_id)


def _parse_counts(body: Any, property_ids: list[str]) -> dict[str, int]:
    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    counts: dict[str, int] = {}
    for item in items:
        property_id = item["propertyId"]
        count = item["collaboratorsCount"]
        if not isinstance(property_id, str) or isinstance(count, bool):
            raise TypeError("Contagem em formato invalido.")
        if not isinstance(count, int) or count < 0:
            raise TypeError("Contagem em formato invalido.")
        counts[property_id] = count

    missing = [property_id for property_id in property_ids if property_id not in counts]
    if missing:
        raise KeyError("A resposta nao trouxe todas as propriedades pedidas.")

    return {property_id: counts[property_id] for property_id in property_ids}
