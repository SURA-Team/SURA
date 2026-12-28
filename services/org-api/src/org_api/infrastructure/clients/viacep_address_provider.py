"""Consulta do endereco pelo CEP no ViaCEP (SPEC-005, D4; ADR-027 e DOC-058).

Adaptado do cliente do `users-api`: o `org-api` tem o proprio, sem passar pelo `sura-common`
(SPEC-005, D4). `GET {base}/{cep}/json/`, enviando so o CEP: sem Bearer, sem identificador de
correlacao e sem nenhum dado do usuario (ADR-027). Timeout, retentativa so de leitura e
circuit breaker (HLD 5.4).

- HTTP 200 com `"erro": true`: CEP nao encontrado, sem contar falha no circuito.
- Outro 4xx: indisponibilidade, sem contar falha no circuito.
- Timeout, falha de rede, HTTP 5xx ou 429 e resposta fora do formato: indisponibilidade,
  que conta como falha do circuito.

O log de falha leva o identificador de correlacao, mas nunca o CEP consultado.
"""

from __future__ import annotations

import re
from typing import Any

import httpx

from org_api.application.ports.address_lookup import AddressProviderUnavailableError
from org_api.domain.address import AddressLookup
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

LOOKUP_PATH = "{postal_code}/json/"
_POSTAL_CODE = re.compile(r"^[0-9]{8}$")
_STATE = re.compile(r"^[A-Z]{2}$")


class ViaCepAddressProvider:
    """Implementa o port AddressProvider; um cliente HTTP compartilhado pelo servico."""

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
        self._failure_log = failure_log or DependencyFailureLog("viacep")

    def find(self, postal_code: str, correlation_id: str | None) -> AddressLookup | None:
        if not _POSTAL_CODE.fullmatch(postal_code):
            # O CEP chega validado pela rota; a checagem impede montar outro caminho.
            raise ValueError("postal_code deve ter 8 digitos.")

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise AddressProviderUnavailableError from exc

        response = self._get_with_retry(postal_code, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500 or response.status_code == httpx.codes.TOO_MANY_REQUESTS:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._failure_log.record(HTTP_STATUS, correlation_id, status_code=response.status_code)
            raise AddressProviderUnavailableError

        try:
            address = _parse(postal_code, response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise AddressProviderUnavailableError from exc

        self._circuit_breaker.record_success()

        return address

    def _get_with_retry(self, postal_code: str, correlation_id: str | None) -> httpx.Response:
        path = LOOKUP_PATH.format(postal_code=postal_code)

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
                raise AddressProviderUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


def _parse(postal_code: str, payload: Any) -> AddressLookup | None:
    """`PropertyAddressLookup` a partir da resposta do ViaCEP; None para `"erro": true`.

    O ViaCEP ja respondeu o erro como booleano e como texto (`"true"`): os dois valem.
    Logradouro e bairro podem vir vazios (CEP geral de cidade); cidade e UF, nao.
    """

    if not isinstance(payload, dict):
        raise TypeError("resposta deve ser um objeto.")

    if payload.get("erro") in (True, "true"):
        return None

    street = payload["logradouro"]
    district = payload["bairro"]
    city = payload["localidade"]
    state = payload["uf"]
    for value in (street, district, city, state):
        if not isinstance(value, str):
            raise TypeError("campos do endereco devem ser texto.")

    if not city.strip() or not _STATE.fullmatch(state):
        raise ValueError("cidade ou UF fora do formato.")

    return AddressLookup(
        postal_code=postal_code,
        street=street.strip(),
        district=district.strip(),
        city=city.strip(),
        state_code=state,
    )
