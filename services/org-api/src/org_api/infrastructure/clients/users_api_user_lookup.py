"""Consulta de usuarios por identificador no Servico de Usuarios (`lookupUsersByIds`).

Usada na conferencia dos responsaveis da propriedade e nos nomes da leitura (SPEC-013,
research D3 e D4; TASK-DOC-084). Com timeout, uma retentativa e circuit breaker (HLD
5.4). A operacao e de consumo interno e nao exige credencial de usuario: o access token
de quem chama nao e enviado. O token de servico do ADR-031 fica para a TASK-USER-034
(plan.md, "Acompanhamento de complexidade").

A operacao aceita ate 100 identificadores por chamada; acima disso, os identificadores
distintos sao divididos em lotes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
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
from org_api.infrastructure.clients.service_token import internal_call_headers

USER_LOOKUP_PATH = "users/lookup"
# Maximo de parametros `id` por chamada no contrato de Usuarios.
USER_LOOKUP_BATCH_SIZE = 100


class UsersApiUserLookupClient:
    """Cliente HTTP sincrono de `lookupUsersByIds`, compartilhado pelo servico."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
        service_token: Callable[[], str | None] | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._service_token = service_token
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog("users-api")

    def for_request(self, correlation_id: str | None) -> UsersApiUserLookup:
        """Consulta ligada a correlacao da requisicao em andamento."""

        return UsersApiUserLookup(self, correlation_id)

    def lookup(
        self,
        user_ids: Sequence[str],
        correlation_id: str | None,
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> dict[str, UserLookupItem]:
        """Consulta os identificadores distintos, em lotes de 100; qualquer falha vira
        indisponibilidade, sem resultado parcial."""

        distinct = list(dict.fromkeys(user_ids))
        found: dict[str, UserLookupItem] = {}

        for start in range(0, len(distinct), USER_LOOKUP_BATCH_SIZE):
            batch = distinct[start : start + USER_LOOKUP_BATCH_SIZE]
            for item in self._lookup_batch(batch, correlation_id, property_id, sector_id):
                found[item.id] = item

        return found

    def _lookup_batch(
        self,
        user_ids: list[str],
        correlation_id: str | None,
        property_id: str | None,
        sector_id: str | None = None,
    ) -> tuple[UserLookupItem, ...]:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise UserLookupUnavailableError from exc

        params: list[tuple[str, str]] = [("id", user_id) for user_id in user_ids]
        if property_id is not None:
            params.append(("propertyId", property_id))
        if sector_id is not None:
            params.append(("sectorId", sector_id))

        response = self._get_with_retry(params, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta: sem contar falha de
                # disponibilidade.
                self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise UserLookupUnavailableError

        try:
            items = _parse_items(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise UserLookupUnavailableError from exc

        self._circuit_breaker.record_success()

        return items

    def _get_with_retry(
        self,
        params: list[tuple[str, str]],
        correlation_id: str | None,
    ) -> httpx.Response:
        # Sem o token do usuario: consumo interno (TASK-DOC-084). Fora de `local` e `test`,
        # leva o token de servico do ADR-031 (TASK-USER-034).
        headers = internal_call_headers(None, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(USER_LOOKUP_PATH, params=params, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise UserLookupUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class UsersApiUserLookup:
    """Implementa o port UserLookup para uma requisicao."""

    def __init__(self, client: UsersApiUserLookupClient, correlation_id: str | None) -> None:
        self._client = client
        self._correlation_id = correlation_id

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Mapping[str, UserLookupItem]:
        if not user_ids:
            return {}

        return self._client.lookup(user_ids, self._correlation_id, property_id, sector_id)


def _parse_items(body: Any) -> tuple[UserLookupItem, ...]:
    """Le os itens de `UserLookupItem`: `id` e `managerCandidate` sao obrigatorios; `status`
    e `sectorCollaborator`, da SPEC-009, sao lidos quando vem."""

    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    return tuple(_parse_item(item) for item in items)


def _parse_item(item: Any) -> UserLookupItem:
    user_id = item["id"]
    name = item.get("name")
    candidate = item["managerCandidate"]
    if not isinstance(user_id, str) or not user_id:
        raise TypeError("Usuario em formato invalido.")
    if name is not None and not isinstance(name, str):
        raise TypeError("Usuario em formato invalido.")
    if not isinstance(candidate, bool):
        raise TypeError("Usuario em formato invalido.")
    status = item.get("status")
    sector_collaborator = item.get("sectorCollaborator")
    if status is not None and not isinstance(status, str):
        raise TypeError("Usuario em formato invalido.")
    if sector_collaborator is not None and not isinstance(sector_collaborator, bool):
        raise TypeError("Usuario em formato invalido.")

    return UserLookupItem(
        id=user_id,
        name=name or None,
        manager_candidate=candidate,
        status=status,
        sector_collaborator=sector_collaborator,
        property_id=_optional_id(item.get("propertyId")),
        job_title_id=_optional_id(item.get("jobTitleId")),
    )


def _optional_id(value: Any) -> str | None:
    """`propertyId` e `jobTitleId` do vinculo, opcionais (SPEC-013, research D10)."""

    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError("Usuario em formato invalido.")

    return value or None
