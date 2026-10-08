"""Contagem de colaboradores pelo Servico de Usuarios (ADR-016).

Chama `GET /users/link-counts` (operacao `countPropertyUserLinks` do contrato de
Usuarios), que conta ate 100 propriedades por chamada. Segue a secao 5.4 do HLD geral:
timeout, uma retentativa por ser leitura idempotente, circuit breaker e propagacao do
identificador de correlacao. O caminho e relativo a `USERS_API_BASE_URL`, que inclui o
prefixo publico `/api/v1` (ADR-012); no mock do ADR-021, a base nao tem o prefixo.

A chamada repassa o access token do usuario, como a consulta de permissoes a Auth API.
A autenticacao entre servicos ainda nao tem ADR e esta PENDENTE no contrato de
Usuarios. O cache de vida curta e a listagem de vinculos ficam na TASK-ORG-005.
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
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries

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
            raise CollaboratorCountUnavailableError from exc

        response = self._get_with_retry(property_ids, access_token, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta (token, permissao ou
                # parametro): a contagem nao sai, sem contar falha de disponibilidade.
                self._circuit_breaker.record_success()
            raise CollaboratorCountUnavailableError

        try:
            counts = _parse_counts(response.json(), property_ids)
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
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
