"""Chamada HTTP de leitura a outro servico, com timeout, retentativa e circuit breaker.

Base comum dos clientes do Chat (HLD geral, secao 5.4). So leituras idempotentes passam
por aqui, entao a falha de rede e o 5xx sao repetidos ate `max_retries` vezes. O
identificador de correlacao segue em `X-Correlation-ID`. O motivo da falha vai para o log
tecnico; quem chama recebe `DependencyUnavailableError` e decide a resposta.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from chat_api.application.errors import DependencyUnavailableError
from chat_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from chat_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    INVALID_RESPONSE,
    NETWORK_ERROR,
    DependencyFailureLog,
)

QueryParams = Sequence[tuple[str, str | int]]


class InternalHttpCaller:
    """Faz GETs a um servico, contando as falhas num circuit breaker unico."""

    def __init__(
        self,
        dependency: str,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
    ) -> None:
        self.dependency = dependency
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self.failure_log = failure_log or DependencyFailureLog(dependency)

    def get(
        self,
        path: str,
        *,
        params: QueryParams | None = None,
        headers: Mapping[str, str] | None = None,
        correlation_id: str | None,
        accepted_status_codes: frozenset[int] = frozenset({httpx.codes.OK}),
    ) -> httpx.Response:
        """GET com as protecoes; devolve a resposta se o status estiver entre os aceitos.

        Um status fora dos aceitos vira `DependencyUnavailableError`: 5xx conta como falha
        do circuito; 4xx nao, porque o servico respondeu.
        """

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self.failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise DependencyUnavailableError(self.dependency) from exc

        request_headers = dict(headers or {})
        if correlation_id:
            request_headers[CORRELATION_ID_HEADER] = correlation_id

        response: httpx.Response | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, params=params, headers=request_headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self.failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise DependencyUnavailableError(self.dependency) from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue
            break

        assert response is not None
        if response.status_code in accepted_status_codes:
            return response

        if response.status_code >= 500:
            self._circuit_breaker.record_failure()
        else:
            self._circuit_breaker.record_success()
        self.failure_log.record(HTTP_STATUS, correlation_id, status_code=response.status_code)
        raise DependencyUnavailableError(self.dependency)

    def record_success(self) -> None:
        self._circuit_breaker.record_success()

    def record_invalid_response(self, correlation_id: str | None, error: Exception) -> None:
        """Resposta fora do contrato: conta como falha e vira indisponibilidade."""

        self._circuit_breaker.record_failure()
        self.failure_log.record(INVALID_RESPONSE, correlation_id, error_type=type(error).__name__)
