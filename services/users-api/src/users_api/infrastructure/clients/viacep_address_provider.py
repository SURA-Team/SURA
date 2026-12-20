"""Consulta do CEP no ViaCEP (ADR-027, TASK-USER-016).

`GET {base}/{cep}/json/`, enviando so o CEP: sem Bearer, sem identificador de correlacao e
sem nenhum dado do usuario. Timeout, retentativa so de leitura e circuit breaker (HLD
5.4). `"erro": true` e CEP nao encontrado; timeout, falha de rede, HTTP 5xx ou 429 e
resposta fora do formato contam como falha do circuito e viram indisponibilidade.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
from sura_common.logging import build_log_record

from users_api.application.ports.address_lookup import AddressProviderUnavailableError
from users_api.domain.address import Address
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

LOOKUP_PATH = "{postal_code}/json/"
_POSTAL_CODE = re.compile(r"^[0-9]{8}$")
_STATE = re.compile(r"^[A-Z]{2}$")

logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class ViaCepAddressProvider:
    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env

    def find(self, postal_code: str) -> Address | None:
        if not _POSTAL_CODE.fullmatch(postal_code):
            # O CEP chega validado pela rota; a checagem impede montar outro caminho.
            raise ValueError("postal_code deve ter 8 digitos.")

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open")
            raise AddressProviderUnavailableError from exc

        response = self._get_with_retry(postal_code)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500 or response.status_code == httpx.codes.TOO_MANY_REQUESTS:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._log_failure("http_status", statusCode=response.status_code)
            raise AddressProviderUnavailableError

        try:
            address = _parse(postal_code, response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._log_failure("invalid_response", errorType=type(exc).__name__)
            raise AddressProviderUnavailableError from exc

        self._circuit_breaker.record_success()

        return address

    def _get_with_retry(self, postal_code: str) -> httpx.Response:
        path = LOOKUP_PATH.format(postal_code=postal_code)

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure("network_error", errorType=type(exc).__name__)
                raise AddressProviderUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(self, reason: str, **fields: Any) -> None:
        """Log JSON em camelCase (ADR-010), sem o CEP consultado."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="viacep",
            reason=reason,
            **fields,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))


def _parse(postal_code: str, payload: Any) -> Address | None:
    """`AddressLookup` a partir da resposta do ViaCEP; None para `"erro": true`.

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

    return Address(
        postal_code=postal_code,
        street=street.strip(),
        district=district.strip(),
        city=city.strip(),
        state=state,
    )
