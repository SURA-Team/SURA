"""Consulta da empresa pelo CNPJ na BrasilAPI (ADR-033, TASK-ORG-054).

`GET {base}/cnpj/v1/{cnpj}`, enviando so o CNPJ: sem Bearer, sem identificador de correlacao
e sem nenhum dado do usuario (ADR-033). Timeout, retentativa so de leitura e circuit breaker
(HLD 5.4), como a consulta por CEP do ADR-027.

- HTTP 200: le so `nome_fantasia` e `razao_social`; o resto da resposta, como o quadro de
  socios, e descartado aqui e nao vai para log (ADR-033).
- Outro 4xx, como 404 (CNPJ nao encontrado) ou 400 (CNPJ recusado pela BrasilAPI): empresa
  nao encontrada, sem contar falha no circuito.
- Timeout, falha de rede, HTTP 5xx ou 429 e resposta fora do formato: indisponibilidade,
  que conta como falha do circuito.

O log de falha leva o identificador de correlacao, mas nunca o CNPJ consultado.
"""

from __future__ import annotations

import re
from typing import Any

import httpx

from org_api.application.ports.company_lookup import CompanyProviderUnavailableError
from org_api.domain.company import CompanyLookup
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

LOOKUP_PATH = "cnpj/v1/{document}"
# CNPJ ja validado pela rota, sem mascara e em maiusculas, inclusive com letras (SPEC-021,
# pesquisa D7). Se a BrasilAPI ainda nao reconhecer o CNPJ com letras, a resposta 4xx vira
# empresa nao encontrada.
_DOCUMENT = re.compile(r"^[0-9A-Z]{12}[0-9]{2}$")


class BrasilApiCompanyProvider:
    """Implementa o port CompanyProvider; um cliente HTTP compartilhado pelo servico."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog("brasilapi")

    def find(self, document: str, correlation_id: str | None) -> CompanyLookup | None:
        if not _DOCUMENT.fullmatch(document):
            # O CNPJ chega validado pela rota; a checagem impede montar outro caminho.
            raise ValueError("document deve ter 14 caracteres, sem mascara.")

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise CompanyProviderUnavailableError from exc

        response = self._get_with_retry(document, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500 or response.status_code == httpx.codes.TOO_MANY_REQUESTS:
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    HTTP_STATUS, correlation_id, status_code=response.status_code
                )
                raise CompanyProviderUnavailableError

            # A BrasilAPI respondeu e nao tem a empresa: nao e falha de disponibilidade.
            self._circuit_breaker.record_success()
            return None

        try:
            company = _parse(document, response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise CompanyProviderUnavailableError from exc

        self._circuit_breaker.record_success()

        return company

    def _get_with_retry(self, document: str, correlation_id: str | None) -> httpx.Response:
        path = LOOKUP_PATH.format(document=document)

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise CompanyProviderUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


def _parse(document: str, payload: Any) -> CompanyLookup:
    """`CompanyLookup` a partir da resposta da BrasilAPI.

    O nome sugerido e o nome fantasia e, sem ele, a razao social (ADR-033). A BrasilAPI manda
    `nome_fantasia` vazio ou nulo quando a empresa nao tem nome fantasia.
    """

    if not isinstance(payload, dict):
        raise TypeError("resposta deve ser um objeto.")

    trade_name = _optional_text(payload.get("nome_fantasia"))
    legal_name = _optional_text(payload.get("razao_social"))

    return CompanyLookup(document=document, suggested_name=trade_name or legal_name)


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError("nome da empresa deve ser texto.")

    return value.strip() or None
