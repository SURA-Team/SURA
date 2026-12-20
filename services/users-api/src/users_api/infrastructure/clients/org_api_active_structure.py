"""Cliente de `getActiveStructureTree` (`GET /structure-tree`) no org-api (SPEC-019, T011).

Timeout, 1 retentativa e circuit breaker (HLD 5.4; research D9), como os demais clientes do
org-api, com o token de servico do ADR-031 para o destino `estrutura-organizacional`. O
Bearer do usuario nao e repassado. Qualquer falha (rede, circuito aberto, 401, 403, 5xx ou
resposta fora do formato) vira StructureUnavailableError, e a operacao responde 503. O log
de falha e JSON, sem o token.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.ports.active_structure import StructureUnavailableError
from users_api.domain.structure_options import (
    ActiveJobTitle,
    ActiveProperty,
    ActiveSector,
    ActiveStructure,
)
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

STRUCTURE_TREE_PATH = "structure-tree"


class OrgApiActiveStructure:
    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
        service_token: Callable[[], str | None] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env
        self._service_token = service_token
        self._logger = logger or _json_stdout_logger(DEPENDENCY_LOGGER_NAME)

    def active_structure(self, correlation_id: str | None) -> ActiveStructure:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open", correlation_id)
            raise StructureUnavailableError from exc

        response = self._get_with_retry(correlation_id)
        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # Respondeu, mas recusou (por exemplo, 401 ou 403 do token de servico).
                self._circuit_breaker.record_success()
            self._log_failure("http_status", correlation_id, statusCode=response.status_code)
            raise StructureUnavailableError

        try:
            tree = _parse_tree(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._log_failure("invalid_response", correlation_id, errorType=type(exc).__name__)
            raise StructureUnavailableError from exc

        self._circuit_breaker.record_success()
        return tree

    def _get_with_retry(self, correlation_id: str | None) -> httpx.Response:
        headers = {}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        token = self._service_token() if self._service_token is not None else None
        if token:
            headers["Authorization"] = f"Bearer {token}"

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(STRUCTURE_TREE_PATH, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure("network_error", correlation_id, errorType=type(exc).__name__)
                raise StructureUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(self, reason: str, correlation_id: str | None, **fields: Any) -> None:
        """Log JSON em camelCase (ADR-010), sem o token."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="org-api",
            reason=reason,
            path=STRUCTURE_TREE_PATH,
            correlationId=correlation_id,
            **fields,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError("Texto esperado.")
    return value


def _texts(values: Any) -> tuple[str, ...]:
    if not isinstance(values, list):
        raise TypeError("Lista esperada.")
    return tuple(_text(value) for value in values)


def _list(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise TypeError("Lista esperada.")
    return value


def _parse_tree(body: Any) -> ActiveStructure:
    """`ActiveStructureTree` do contrato de Estrutura Organizacional."""

    data = body["data"]
    parents: list[tuple[str, str, str | None]] = []
    for item in _list(data["jobTitles"]):
        parent = item["parentJobTitleId"]
        parents.append((_text(item["id"]), _text(item["name"]), None if parent is None else _text(parent)))

    return ActiveStructure(
        properties=tuple(
            ActiveProperty(_text(item["id"]), _text(item["name"]), _text(item["type"]))
            for item in _list(data["properties"])
        ),
        property_type_sectors={
            _text(item["type"]): _texts(item["sectorIds"])
            for item in _list(data["propertyTypeSectors"])
        },
        sectors=tuple(
            ActiveSector(_text(item["id"]), _text(item["name"]), _texts(item["jobTitleIds"]))
            for item in _list(data["sectors"])
        ),
        job_titles=tuple(ActiveJobTitle(*values) for values in parents),
    )
