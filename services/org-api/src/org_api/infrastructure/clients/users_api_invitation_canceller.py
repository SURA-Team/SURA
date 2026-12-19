"""Cliente de `cancelPendingInvitations`, do Servico de Usuarios (SPEC-010, D1, D5, D22 e D24).

A chamada acontece com a transacao do org-api aberta: o timeout e proprio
(`USERS_API_CANCELLATION_TIMEOUT_SECONDS`) e ha no maximo uma repeticao, com a mesma chave. O
Servico de Usuarios devolve a quantidade da chave inteira, entao a repeticao depois de uma
resposta perdida nao cancela duas vezes nem perde a contagem.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.invitation_canceller import (
    CancellationOutcome,
    CancellationRequest,
    CancellationTarget,
    InvitationCancellationError,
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

PENDING_CANCELLATIONS_PATH = "users/invitations/pending-cancellations"
MAX_TARGETS_PER_CALL = 100
MAX_PROPERTY_IDS_PER_TARGET = 1000
# A chamada e uma repeticao (D5). Fixo: cada tentativa alonga a transacao aberta (D18).
MAX_ATTEMPTS = 2
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
_ERROR_CODE_PATTERN = re.compile(r"^[A-Z0-9_]{1,64}$")
# Sem conexao, o pedido nao chegou a sair, e nenhum convite mudou.
_NOT_SENT_ERRORS = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)


@dataclass(frozen=True, slots=True)
class _Failure:
    """Resultado de uma tentativa sem sucesso."""

    outcome: CancellationOutcome | None = None
    status_code: int | None = None
    error_code: str | None = None
    refused: bool = False


class UsersApiInvitationCancellationClient:
    """Cliente HTTP sincrono do cancelamento, compartilhado pelo processo.

    O circuit breaker e so do cancelamento: o 503 dele costuma vir da Auth API, que revoga as
    senhas temporarias, e nao deve impedir as contagens do Servico de Usuarios.
    """

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        failure_log: DependencyFailureLog | None = None,
        service_token: Callable[[], str | None] | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._failure_log = failure_log or DependencyFailureLog("users-api")
        self._service_token = service_token

    def for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiInvitationCanceller:
        """Cancelamento ligado ao token e a correlacao da requisicao em andamento."""

        return UsersApiInvitationCanceller(self, access_token, correlation_id)

    def cancel(
        self,
        request: CancellationRequest,
        access_token: str,
        correlation_id: str | None,
    ) -> int:
        """Cancela em blocos de ate 100 alvos e soma as quantidades (D24)."""

        total = 0
        for number, targets in enumerate(_blocks(request.targets), start=1):
            key = request.operation_key if number == 1 else f"{request.operation_key}:{number}"
            result = self._cancel_block(
                _body(request, key, targets), key, access_token, correlation_id
            )
            if isinstance(result, _Failure):
                # Um bloco anterior ja foi cancelado, qualquer que seja a falha deste.
                raise InvitationCancellationError(
                    outcome=CancellationOutcome.PARTIAL if number > 1 else result.outcome,
                    cancelled_count=total,
                    status_code=result.status_code,
                    error_code=result.error_code,
                    refused=result.refused,
                )
            total += result

        return total

    def _cancel_block(
        self,
        body: dict[str, Any],
        operation_key: str,
        access_token: str,
        correlation_id: str | None,
    ) -> int | _Failure:
        """Quantidade cancelada, ou a ultima falha de uma chamada que tenha saido (D22).

        Uma tentativa sem resposta conclusiva deixa a duvida ate o fim: a recusa da repeticao
        nao prova que a primeira chamada nao cancelou.
        """

        headers = internal_call_headers(access_token, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        failure = _Failure()

        for _ in range(MAX_ATTEMPTS):
            try:
                self._circuit_breaker.before_call()
            except CircuitOpenError:
                self._failure_log.record(CIRCUIT_OPEN, correlation_id)
                break

            try:
                response = self._client.post(
                    PENDING_CANCELLATIONS_PATH, json=body, headers=headers
                )
            except httpx.HTTPError as exc:
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                if not isinstance(exc, _NOT_SENT_ERRORS):
                    failure = _Failure(CancellationOutcome.UNKNOWN)
                continue

            if response.status_code == httpx.codes.OK:
                count = _cancelled_count(response, operation_key)
                if count is not None:
                    self._circuit_breaker.record_success()
                    return count
                self._circuit_breaker.record_failure()
                self._failure_log.record(INVALID_RESPONSE, correlation_id)
                failure = _Failure(CancellationOutcome.UNKNOWN, response.status_code)
                continue

            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            error_code = _error_code(response)
            if 400 <= response.status_code < 500:
                # O servico respondeu: a recusa nao conta para o circuito e nao se repete.
                self._circuit_breaker.record_success()
                return _Failure(failure.outcome, response.status_code, error_code, refused=True)

            self._circuit_breaker.record_failure()
            nothing_changed = (
                response.status_code == httpx.codes.SERVICE_UNAVAILABLE
                and error_code == SERVICE_UNAVAILABLE_CODE
            )
            failure = _Failure(
                failure.outcome if nothing_changed else CancellationOutcome.UNKNOWN,
                response.status_code,
                error_code,
            )

        return failure


class UsersApiInvitationCanceller:
    """Implementa o port InvitationCanceller para uma requisicao."""

    def __init__(
        self,
        client: UsersApiInvitationCancellationClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def cancel(self, request: CancellationRequest) -> int:
        return self._client.cancel(request, self._access_token, self._correlation_id)


def _blocks(targets: tuple[CancellationTarget, ...]) -> Iterator[list[dict[str, Any]]]:
    """Alvos no formato do contrato, divididos nos limites dele."""

    items = [item for target in targets for item in _target_items(target)]
    for start in range(0, len(items), MAX_TARGETS_PER_CALL):
        yield items[start : start + MAX_TARGETS_PER_CALL]


def _target_items(target: CancellationTarget) -> Iterator[dict[str, Any]]:
    """Um item por alvo, ou mais quando as propriedades passam do limite de `propertyIds`."""

    common: dict[str, Any] = {}
    if target.sector_id is not None:
        common["sectorId"] = target.sector_id
    if target.job_title_id is not None:
        common["jobTitleId"] = target.job_title_id
    if not target.property_ids:
        yield common
        return

    for start in range(0, len(target.property_ids), MAX_PROPERTY_IDS_PER_TARGET):
        chunk = target.property_ids[start : start + MAX_PROPERTY_IDS_PER_TARGET]
        yield {**common, "propertyIds": list(chunk)}


def _body(
    request: CancellationRequest, operation_key: str, targets: list[dict[str, Any]]
) -> dict[str, Any]:
    return {
        "operationKey": operation_key,
        "reason": request.reason,
        "origin": {
            "operation": request.operation,
            "resourceType": request.resource_type,
            "resourceId": request.resource_id,
        },
        "targets": targets,
    }


def _cancelled_count(response: httpx.Response, operation_key: str) -> int | None:
    """`cancelledCount` da resposta 200; None quando ela nao segue o contrato."""

    data = _json_object(response).get("data")
    if not isinstance(data, dict) or data.get("operationKey") != operation_key:
        return None
    count = data.get("cancelledCount")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        return None

    return count


def _error_code(response: httpx.Response) -> str | None:
    """Codigo do envelope de erro, so no formato do catalogo, para o log."""

    error = _json_object(response).get("error")
    code = error.get("code") if isinstance(error, dict) else None

    return code if isinstance(code, str) and _ERROR_CODE_PATTERN.fullmatch(code) else None


def _json_object(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}

    return body if isinstance(body, dict) else {}
