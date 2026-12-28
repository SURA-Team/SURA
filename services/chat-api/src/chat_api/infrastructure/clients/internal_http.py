"""Chamada HTTP a outro servico, com timeout, retentativa e circuit breaker.

Base comum dos clientes do Chat (HLD geral, secao 5.4). So chamadas idempotentes passam
por aqui (as leituras e, da SPEC-029, `linkFile` e `unlinkFile`), entao a falha de rede e
o 5xx sao repetidos ate `max_retries` vezes. O
identificador de correlacao segue em `X-Correlation-ID`. O motivo da falha vai para o log
tecnico; quem chama recebe `DependencyUnavailableError` e decide a resposta.

Com um `ServiceTokenProvider`, o token de servico do Chat para o destino vai em
`Authorization` (ADR-031, T086). Sem ele, a chamada sai sem o token, o que so `local` e
`test` aceitam. O token recusado pelo destino (HTTP 401) sai do cache, e a proxima
chamada pede outro. O token e pedido antes do circuit breaker: se a Auth API falhar, a
chamada de teste do circuito meio aberto nao fica reservada para sempre.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import httpx
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError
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
    SERVICE_TOKEN_UNAVAILABLE,
    DependencyFailureLog,
)

QueryParams = Sequence[tuple[str, str | int]]
AUTHORIZATION_HEADER = "Authorization"


class InternalHttpCaller:
    """Chama um servico, contando as falhas num circuit breaker unico."""

    def __init__(
        self,
        dependency: str,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
        service_tokens: ServiceTokenProvider | None = None,
        audience: str | None = None,
    ) -> None:
        if service_tokens is not None and not audience:
            raise ValueError(
                "O destino do token de servico e obrigatorio com o provedor."
            )

        self.dependency = dependency
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self.failure_log = failure_log or DependencyFailureLog(dependency)
        self._service_tokens = service_tokens
        self._audience = audience

    @property
    def sends_service_token(self) -> bool:
        """Se o token de servico vai em `Authorization` (o do usuario vai em outro header)."""

        return self._service_tokens is not None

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

        return self.request(
            "GET",
            path,
            params=params,
            headers=headers,
            correlation_id=correlation_id,
            accepted_status_codes=accepted_status_codes,
        )

    def request(
        self,
        method: str,
        path: str,
        *,
        params: QueryParams | None = None,
        headers: Mapping[str, str] | None = None,
        correlation_id: str | None,
        accepted_status_codes: frozenset[int] = frozenset({httpx.codes.OK}),
    ) -> httpx.Response:
        """Chamada com as protecoes, para os metodos idempotentes: `GET`, e o `PUT` e o
        `DELETE` de `linkFile` e `unlinkFile` (SPEC-029), que o contrato de Arquivos
        declara idempotentes; por isso a falha de rede e o 5xx tambem sao repetidos."""

        request_headers = dict(headers or {})
        if correlation_id:
            request_headers[CORRELATION_ID_HEADER] = correlation_id
        # Antes do circuit breaker: `before_call` reserva a chamada de teste do circuito
        # meio aberto, e so `record_success` ou `record_failure` a liberam.
        if self._service_tokens is not None:
            request_headers[AUTHORIZATION_HEADER] = (
                f"Bearer {self._service_token(correlation_id)}"
            )

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self.failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise DependencyUnavailableError(self.dependency) from exc

        response: httpx.Response | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(
                    method, path, params=params, headers=request_headers
                )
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
        if (
            response.status_code == httpx.codes.UNAUTHORIZED
            and self._service_tokens is not None
        ):
            assert self._audience is not None
            self._service_tokens.invalidate(self._audience)
        self.failure_log.record(
            HTTP_STATUS, correlation_id, status_code=response.status_code
        )
        raise DependencyUnavailableError(self.dependency)

    def _service_token(self, correlation_id: str | None) -> str:
        """Token do destino; a falha na Auth API vira indisponibilidade da dependencia.

        Nao conta no circuit breaker: o destino nem foi chamado.
        """

        assert self._service_tokens is not None and self._audience is not None
        try:
            return self._service_tokens.token_for(self._audience, correlation_id)
        except ServiceTokenUnavailableError as exc:
            self.failure_log.record(
                SERVICE_TOKEN_UNAVAILABLE,
                correlation_id,
                status_code=exc.status_code,
                error_type=exc.error_type,
            )
            raise DependencyUnavailableError(self.dependency) from exc

    def record_success(self) -> None:
        self._circuit_breaker.record_success()

    def record_invalid_response(
        self, correlation_id: str | None, error: Exception
    ) -> None:
        """Resposta fora do contrato: conta como falha e vira indisponibilidade."""

        self._circuit_breaker.record_failure()
        self.failure_log.record(
            INVALID_RESPONSE, correlation_id, error_type=type(error).__name__
        )
