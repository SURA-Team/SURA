"""Consulta do vinculo oficial de quem faz a requisicao no Servico de Usuarios
(`getUserOfficialLink`, SPEC-020, pesquisa D1).

Com timeout, uma retentativa e circuit breaker (HLD 5.4), como as demais consultas ao
Servico de Usuarios. Sem cache: o alcance muda na transferencia. Como a busca dos
candidatos a responsavel, a operacao e de consumo interno e nao recebe o token de quem
chama. Qualquer falha vira indisponibilidade, e a operacao responde 503 (fail closed).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.official_link import (
    OfficialLink,
    OfficialLinkUnavailableError,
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

OFFICIAL_LINK_PATH = "users/{user_id}/official-link"


class UsersApiOfficialLinkClient:
    """Cliente HTTP sincrono de `getUserOfficialLink`, compartilhado pelo servico."""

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

    def for_request(self, correlation_id: str | None) -> UsersApiOfficialLinkReader:
        """Consulta ligada a correlacao da requisicao em andamento."""

        return UsersApiOfficialLinkReader(self, correlation_id)

    def official_link(self, user_id: str, correlation_id: str | None) -> OfficialLink | None:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise OfficialLinkUnavailableError from exc

        response = self._get_with_retry(user_id, correlation_id)

        if response.status_code == httpx.codes.NOT_FOUND:
            # O usuario do token nao existe no Servico de Usuarios: sem vinculo, e a
            # operacao recusa com 403 (FR-011).
            self._circuit_breaker.record_success()
            return None

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._failure_log.record(HTTP_STATUS, correlation_id, status_code=response.status_code)
            raise OfficialLinkUnavailableError

        try:
            link = _parse_link(response.json(), user_id)
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise OfficialLinkUnavailableError from exc

        self._circuit_breaker.record_success()

        return link

    def _get_with_retry(self, user_id: str, correlation_id: str | None) -> httpx.Response:
        headers = internal_call_headers(None, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        path = OFFICIAL_LINK_PATH.format(user_id=quote(user_id, safe=""))

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise OfficialLinkUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class UsersApiOfficialLinkReader:
    """Implementa o port OfficialLinkReader para uma requisicao.

    O vinculo obtido e reaproveitado dentro da requisicao: `getProperty` confere o alcance
    da consulta e o do historico, e uma chamada basta (SPEC-012, D10).
    """

    def __init__(self, client: UsersApiOfficialLinkClient, correlation_id: str | None) -> None:
        self._client = client
        self._correlation_id = correlation_id
        self._links: dict[str, OfficialLink | None] = {}

    def official_link(self, user_id: str) -> OfficialLink | None:
        if user_id not in self._links:
            self._links[user_id] = self._client.official_link(user_id, self._correlation_id)

        return self._links[user_id]


def _parse_link(body: Any, user_id: str) -> OfficialLink | None:
    """Le o `UserOfficialLink`; sem `officialLink`, o usuario nao tem vinculo."""

    data = body["data"]
    if data["id"] != user_id:
        raise ValueError("Resposta de outro usuario.")

    link = data.get("officialLink")
    if link is None:
        return None

    return OfficialLink(
        property_id=_required_text(link["propertyId"]),
        sector_id=_required_text(link["sectorId"]),
        job_title_id=_required_text(link["jobTitleId"]),
    )


def _required_text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError("Vinculo em formato invalido.")

    return value
