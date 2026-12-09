"""Responsaveis de propriedade em Estrutura Organizacional (SPEC-013, T057; ADR-040).

Chama as operacoes internas `checkUserPropertyManagerChange`
(`POST /property-managers/user-changes/check`) e `applyUserPropertyManagerChange`
(`PUT /property-managers/user-changes/{operationId}`), com o corpo
`UserPropertyManagerChangeInput` (pesquisa D5).

Timeout, retentativa e circuit breaker (HLD 5.4), como os demais clientes do org-api. As
duas operacoes sao idempotentes, `apply` pela chave da operacao: queda de conexao e 5xx sao
repetidos com a mesma chave e o mesmo corpo ate `max_retries`.

Sem token de servico, como as demais chamadas internas, ate a TASK-USER-034 (plan.md,
"Acompanhamento de complexidade"; ADR-031). `service_token` e o ponto de injecao: quando
devolve um token, ele vai em `Authorization`. O Bearer do usuario nao e repassado.

Os 409 `USER_IS_LAST_PROPERTY_MANAGER` e `USER_IS_PRIMARY_PROPERTY_MANAGER` e o 400 com
`details.field` igual a `primaryManagers` viram erros proprios (pesquisa D9). Qualquer
outra resposta, inclusive o 401 do token de servico e o 409 `OPERATION_ID_CONFLICT`, vira
indisponibilidade (HTTP 503), e a operacao nao e feita.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from functools import partial
from typing import Any, NoReturn
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.errors import InvalidFieldError
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
    PropertyManagersUnavailableError,
)
from users_api.domain.property_managers import (
    LastManagerProperty,
    PrimaryManagerBlock,
    PropertyManagerChange,
    PropertyManagerChangeResult,
    PropertyManagerEffect,
    PropertyManagerWarning,
    RemainingManager,
)
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

CHECK_PATH = "property-managers/user-changes/check"
APPLY_PATH = "property-managers/user-changes/{operation_id}"
LAST_MANAGER_CODE = "USER_IS_LAST_PROPERTY_MANAGER"
PRIMARY_MANAGER_CODE = "USER_IS_PRIMARY_PROPERTY_MANAGER"
OPERATION_ID_CONFLICT_CODE = "OPERATION_ID_CONFLICT"
VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
PRIMARY_MANAGERS_FIELD = "primaryManagers"


class OrgApiPropertyManagers:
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

    def check(
        self, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        return self._call("POST", CHECK_PATH, change, correlation_id, operation_id=None)

    def apply(
        self, operation_id: str, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        path = APPLY_PATH.format(operation_id=quote(operation_id, safe=""))
        return self._call("PUT", path, change, correlation_id, operation_id=operation_id)

    def _call(
        self,
        method: str,
        path: str,
        change: PropertyManagerChange,
        correlation_id: str | None,
        operation_id: str | None,
    ) -> PropertyManagerChangeResult:
        log = partial(self._log_failure, correlation_id=correlation_id, operation_id=operation_id)
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            log("circuit_open")
            raise PropertyManagersUnavailableError from exc

        response = self._send_with_retry(method, path, _body(change), correlation_id, log)

        if response.status_code >= 500:
            self._circuit_breaker.record_failure()
            log("http_status", statusCode=response.status_code)
            raise PropertyManagersUnavailableError

        if response.status_code == httpx.codes.OK:
            try:
                result = _result(response.json()["data"])
            except (ValueError, KeyError, TypeError) as exc:
                self._circuit_breaker.record_failure()
                log("invalid_response", errorType=type(exc).__name__)
                raise PropertyManagersUnavailableError from exc
            self._circuit_breaker.record_success()
            return result

        # Respondeu: um bloqueio ou uma recusa nao e falha do circuito.
        self._circuit_breaker.record_success()
        self._raise_refusal(response, log)

    def _raise_refusal(self, response: httpx.Response, log: Callable[..., None]) -> NoReturn:
        code, details = _error(response)
        try:
            if response.status_code == httpx.codes.CONFLICT and code == LAST_MANAGER_CODE:
                raise LastPropertyManagerError(
                    _texts(details["propertyIds"]), _last_properties(details.get("properties"))
                )
            if response.status_code == httpx.codes.CONFLICT and code == PRIMARY_MANAGER_CODE:
                raise PrimaryPropertyManagerError(_blocks(details["properties"]))
        except (KeyError, TypeError) as exc:
            log("invalid_response", statusCode=response.status_code, errorType=type(exc).__name__)
            raise PropertyManagersUnavailableError from exc

        if (
            response.status_code == httpx.codes.BAD_REQUEST
            and code == VALIDATION_ERROR_CODE
            and details.get("field") == PRIMARY_MANAGERS_FIELD
        ):
            raise InvalidFieldError(PRIMARY_MANAGERS_FIELD)

        if response.status_code == httpx.codes.CONFLICT and code == OPERATION_ID_CONFLICT_CODE:
            # Mesma chave com outro corpo: a operacao anterior foi pedida de outro jeito.
            log("operation_id_conflict", statusCode=response.status_code)
        else:
            log("http_status", statusCode=response.status_code, errorCode=code)
        raise PropertyManagersUnavailableError

    def _send_with_retry(
        self,
        method: str,
        path: str,
        body: dict[str, Any],
        correlation_id: str | None,
        log: Callable[..., None],
    ) -> httpx.Response:
        headers = {}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        token = self._service_token() if self._service_token is not None else None
        if token:
            headers["Authorization"] = f"Bearer {token}"

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(method, path, json=body, headers=headers)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                log("network_error", errorType=type(exc).__name__)
                raise PropertyManagersUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(
        self,
        reason: str,
        correlation_id: str | None,
        operation_id: str | None,
        **fields: Any,
    ) -> None:
        """Log JSON em camelCase (ADR-010), com a chave da operacao e sem o corpo."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="org-api",
            reason=reason,
            correlationId=correlation_id,
            operationId=operation_id,
            **fields,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))


def _body(change: PropertyManagerChange) -> dict[str, Any]:
    """`UserPropertyManagerChangeInput`; origem, destino e setor de destino so na
    transferencia."""

    body: dict[str, Any] = {"userId": change.user_id, "kind": change.kind.value}
    if change.origin_property_id is not None:
        body["originPropertyId"] = change.origin_property_id
    if change.destination_property_id is not None:
        body["destinationPropertyId"] = change.destination_property_id
    if change.destination_sector_id is not None:
        body["destinationSectorId"] = change.destination_sector_id
    if change.primary_managers is not None:
        body["primaryManagers"] = [
            {"propertyId": choice.property_id, "userId": choice.user_id}
            for choice in change.primary_managers
        ]

    return body | {"requestedBy": change.requested_by}


def _result(data: Any) -> PropertyManagerChangeResult:
    """`UserPropertyManagerChangeResult`; formato inesperado levanta TypeError ou KeyError."""

    if not isinstance(data, dict):
        raise TypeError("data deve ser um objeto.")

    return PropertyManagerChangeResult(
        effects=tuple(
            PropertyManagerEffect(
                property_id=_text(item["propertyId"]),
                property_name=_text(item["propertyName"]),
                change=_text(item["change"]),
                new_primary_user_id=_optional_text(item.get("newPrimaryUserId")),
            )
            for item in _objects(data["effects"])
        ),
        warnings=tuple(
            PropertyManagerWarning(
                code=_text(item["code"]),
                property_id=_text(item["propertyId"]),
                property_name=_optional_text(item.get("propertyName")),
            )
            for item in _objects(data["warnings"])
        ),
    )


def _blocks(items: Any) -> tuple[PrimaryManagerBlock, ...]:
    return tuple(
        PrimaryManagerBlock(
            property_id=_text(item["propertyId"]),
            property_name=_text(item["propertyName"]),
            remaining_managers=tuple(
                RemainingManager(user_id) for user_id in _texts(item["remainingManagerIds"])
            ),
        )
        for item in _objects(items)
    )


def _last_properties(items: Any) -> tuple[LastManagerProperty, ...]:
    """`details.properties` do 409 do ultimo responsavel; ausente, fica vazio (research D11)."""

    if items is None:
        return ()

    return tuple(
        LastManagerProperty(
            property_id=_text(item["propertyId"]), property_name=_text(item["propertyName"])
        )
        for item in _objects(items)
    )


def _objects(items: Any) -> list[dict[str, Any]]:
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise TypeError("Lista de objetos esperada.")

    return items


def _texts(items: Any) -> tuple[str, ...]:
    if not isinstance(items, list):
        raise TypeError("Lista de textos esperada.")

    return tuple(_text(item) for item in items)


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError("Texto esperado.")

    return value


def _optional_text(value: Any) -> str | None:
    return None if value is None else _text(value)


def _error(response: httpx.Response) -> tuple[str | None, dict[str, Any]]:
    """Codigo e `details` do erro; sem eles, nulo e vazio."""

    try:
        error = response.json()["error"]
        code = error.get("code")
        details = error.get("details") or {}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, {}

    return (code if isinstance(code, str) else None), (details if isinstance(details, dict) else {})
