"""Nomes de propriedades e cargos em Estrutura Organizacional (SPEC-013, research D10).

Chama as operacoes internas `lookupPropertiesByIds` (`GET /properties/lookup`) e
`lookupJobTitlesByIds` (`GET /job-titles/lookup`), com ate 100 parametros `id` por chamada.
Usadas so no 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, para mostrar o cargo e a propriedade
do vinculo de cada responsavel que fica.

Timeout, retentativa e circuit breaker (HLD 5.4), como os demais clientes do org-api. Sem
token de servico, como as demais chamadas internas, ate a TASK-USER-034 (plan.md,
"Acompanhamento de complexidade"; ADR-031): `service_token` e o ponto de injecao. O Bearer
do usuario nao e repassado. Qualquer falha vira StructureNamesUnavailableError, e quem chama
segue sem os nomes.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from typing import Any

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.ports.structure_names import StructureNamesUnavailableError
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

PROPERTIES_LOOKUP_PATH = "properties/lookup"
JOB_TITLES_LOOKUP_PATH = "job-titles/lookup"
# Maximo de parametros `id` por chamada (`LookupIds` do contrato de Estrutura Organizacional).
LOOKUP_BATCH_SIZE = 100


class OrgApiStructureNames:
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

    def property_names(
        self, property_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, str]:
        return self._names(PROPERTIES_LOOKUP_PATH, property_ids, correlation_id)

    def job_title_names(
        self, job_title_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, str]:
        return self._names(JOB_TITLES_LOOKUP_PATH, job_title_ids, correlation_id)

    def _names(
        self, path: str, ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, str]:
        distinct = list(dict.fromkeys(ids))
        names: dict[str, str] = {}
        for start in range(0, len(distinct), LOOKUP_BATCH_SIZE):
            batch = distinct[start : start + LOOKUP_BATCH_SIZE]
            names.update(self._batch(path, batch, correlation_id))

        return names

    def _batch(
        self, path: str, ids: list[str], correlation_id: str | None
    ) -> dict[str, str]:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open", path, correlation_id)
            raise StructureNamesUnavailableError from exc

        response = self._get_with_retry(path, ids, correlation_id)
        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # Respondeu, mas recusou (por exemplo, 401 ou 403 do token de servico).
                self._circuit_breaker.record_success()
            self._log_failure(
                "http_status", path, correlation_id, statusCode=response.status_code
            )
            raise StructureNamesUnavailableError

        try:
            names = _parse_names(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._log_failure(
                "invalid_response", path, correlation_id, errorType=type(exc).__name__
            )
            raise StructureNamesUnavailableError from exc

        self._circuit_breaker.record_success()
        return names

    def _get_with_retry(
        self, path: str, ids: list[str], correlation_id: str | None
    ) -> httpx.Response:
        headers = {}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        token = self._service_token() if self._service_token is not None else None
        if token:
            headers["Authorization"] = f"Bearer {token}"
        params = [("id", item_id) for item_id in ids]

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, params=params, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure(
                    "network_error", path, correlation_id, errorType=type(exc).__name__
                )
                raise StructureNamesUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(
        self, reason: str, path: str, correlation_id: str | None, **fields: Any
    ) -> None:
        """Log JSON em camelCase (ADR-010), sem os identificadores consultados."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="org-api",
            reason=reason,
            path=path,
            correlationId=correlation_id,
            **fields,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))


def _parse_names(body: Any) -> dict[str, str]:
    """`id` e `name` de cada item de `PropertyLookupItem` ou `JobTitleLookupItem`."""

    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    names: dict[str, str] = {}
    for item in items:
        item_id, name = item["id"], item["name"]
        if not isinstance(item_id, str) or not isinstance(name, str) or not item_id:
            raise TypeError("Item em formato invalido.")
        names[item_id] = name

    return names
