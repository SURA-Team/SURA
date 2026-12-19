"""Busca dos candidatos a responsavel de propriedade no Servico de Usuarios
(`listPropertyManagerCandidates`, TASK-ORG-020).

Com timeout, uma retentativa e circuit breaker (HLD 5.4), como as contagens do Servico de
Usuarios. A operacao nao exige credencial de usuario (`security: []`): o `org-api` ja
verificou `structures.properties.read`, e o access token de quem chama nao e enviado (D1).
Sem cache: a lista acompanha a busca digitada no campo "Responsavel".
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectoryUnavailableError,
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

PROPERTY_MANAGER_CANDIDATES_PATH = "users/property-manager-candidates"


class UsersApiPropertyManagerClient:
    """Cliente HTTP sincrono de `listPropertyManagerCandidates`, compartilhado pelo servico."""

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

    def for_request(self, correlation_id: str | None) -> UsersApiPropertyManagerDirectory:
        """Busca ligada a correlacao da requisicao em andamento."""

        return UsersApiPropertyManagerDirectory(self, correlation_id)

    def search(
        self,
        query: str | None,
        limit: int,
        correlation_id: str | None,
        property_id: str | None = None,
    ) -> tuple[PropertyManager, ...]:
        """Uma busca com circuit breaker e retentativa; qualquer falha vira indisponibilidade."""

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise PropertyManagerDirectoryUnavailableError from exc

        params: list[tuple[str, str]] = [("limit", str(limit))]
        if query is not None:
            params.insert(0, ("query", query))
        if property_id is not None:
            params.append(("propertyId", property_id))

        response = self._get_with_retry(params, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta: a busca nao sai, sem contar
                # falha de disponibilidade.
                self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise PropertyManagerDirectoryUnavailableError

        try:
            managers = _parse_candidates(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise PropertyManagerDirectoryUnavailableError from exc

        self._circuit_breaker.record_success()

        return managers

    def _get_with_retry(
        self,
        params: list[tuple[str, str]],
        correlation_id: str | None,
    ) -> httpx.Response:
        # Sem o token do usuario: a operacao e de consumo interno (D1). Fora de `local` e
        # `test`, leva o token de servico do ADR-031 (TASK-USER-034).
        headers = internal_call_headers(None, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(
                    PROPERTY_MANAGER_CANDIDATES_PATH, params=params, headers=headers
                )
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise PropertyManagerDirectoryUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class UsersApiPropertyManagerDirectory:
    """Implementa o port PropertyManagerDirectory para uma requisicao."""

    def __init__(
        self,
        client: UsersApiPropertyManagerClient,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._correlation_id = correlation_id

    def search(
        self, query: str | None, limit: int, property_id: str | None = None
    ) -> Sequence[PropertyManager]:
        return self._client.search(query, limit, self._correlation_id, property_id)


def _parse_candidates(body: Any) -> tuple[PropertyManager, ...]:
    """Le os itens de `PropertyManagerCandidate`; `id` e `name` sao obrigatorios."""

    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    return tuple(
        PropertyManager(
            id=_required_text(item["id"]),
            name=_required_text(item["name"]),
            phone=_optional_text(item.get("phone")),
            email=_optional_text(item.get("email")),
            # Vinculo oficial, opcional; vira nome no servico (SPEC-013, research D10).
            property_id=_optional_text(item.get("propertyId")) or None,
            job_title_id=_optional_text(item.get("jobTitleId")) or None,
        )
        for item in items
    )


def _required_text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError("Candidato em formato invalido.")

    return value


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError("Candidato em formato invalido.")

    return value
