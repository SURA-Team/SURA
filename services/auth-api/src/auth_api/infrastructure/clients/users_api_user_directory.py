"""Consultas da Auth API ao Servico de Usuarios (TASK-AUTH-029, ADR-025).

`findUserIdentityByEmail` e `getUserIdentity` do contrato de Usuarios, com timeout,
retentativa so de leitura e circuit breaker (HLD 5.4). A retentativa cobre queda de
conexao e HTTP 5xx; um timeout nao e repetido, para a consulta terminar no tempo
configurado. A autenticacao entre servicos esta PENDENTE e depende de ADR proprio.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from auth_api.application.ports.user_directory import (
    UserDirectoryUnavailableError,
    UserIdentity,
)
from auth_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from auth_api.settings import AuthSettings

logger = logging.getLogger(__name__)

IDENTITY_BY_EMAIL_PATH = "users/identity"
IDENTITY_BY_ID_PATH = "users/{user_id}/identity"
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"


class UsersApiUserDirectory:
    """Cliente HTTP sincrono das consultas de identidade, compartilhado pelo servico.

    O circuit breaker e unico para as duas consultas: depois das falhas seguidas, o
    Servico de Usuarios deixa de ser chamado ate o fim do intervalo de reabertura.
    """

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries

    def find_by_email(
        self,
        email: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None:
        """Localiza o usuario pelo e-mail, ja em minusculas (contrato de Usuarios)."""

        return self._lookup(IDENTITY_BY_EMAIL_PATH, {"email": email}, correlation_id)

    def get_by_id(
        self,
        user_id: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None:
        path = IDENTITY_BY_ID_PATH.format(user_id=quote(user_id, safe=""))

        return self._lookup(path, None, correlation_id)

    def _lookup(
        self,
        path: str,
        params: dict[str, str] | None,
        correlation_id: str | None,
    ) -> UserIdentity | None:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            _log_failure("circuit_open", correlation_id)
            raise UserDirectoryUnavailableError from exc

        response = self._get_with_retry(path, params, correlation_id)

        if response.status_code == httpx.codes.NOT_FOUND and _is_user_not_found(response):
            self._circuit_breaker.record_success()
            return None

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta: nao e falha de disponibilidade.
                self._circuit_breaker.record_success()
            _log_failure("http_status", correlation_id, status_code=response.status_code)
            raise UserDirectoryUnavailableError

        try:
            identity = _parse_identity(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            _log_failure("invalid_response", correlation_id, error_type=type(exc).__name__)
            raise UserDirectoryUnavailableError from exc

        self._circuit_breaker.record_success()

        return identity

    def _get_with_retry(
        self,
        path: str,
        params: dict[str, str] | None,
        correlation_id: str | None,
    ) -> httpx.Response:
        headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, params=params, headers=headers)
            except httpx.TimeoutException as exc:
                # Nao repete: a consulta termina no tempo configurado.
                self._circuit_breaker.record_failure()
                _log_failure("timeout", correlation_id)
                raise UserDirectoryUnavailableError from exc
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                _log_failure("network_error", correlation_id, error_type=type(exc).__name__)
                raise UserDirectoryUnavailableError from exc
            except httpx.HTTPError as exc:
                # Qualquer outro erro do httpx conta como falha, para o circuito nao travar.
                self._circuit_breaker.record_failure()
                _log_failure("http_error", correlation_id, error_type=type(exc).__name__)
                raise UserDirectoryUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


def build_users_api_user_directory(settings: AuthSettings) -> UsersApiUserDirectory:
    """Monta o cliente a partir de USERS_API_* (TASK-AUTH-029)."""

    return UsersApiUserDirectory(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.users_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
        ),
        max_retries=settings.users_api_max_retries,
    )


def _is_user_not_found(response: httpx.Response) -> bool:
    """So o USER_NOT_FOUND do contrato vale como ausencia; outro 404 e falha de configuracao."""

    try:
        return response.json()["error"]["code"] == USER_NOT_FOUND_CODE
    except (ValueError, KeyError, TypeError):
        return False


def _parse_identity(body: Any) -> UserIdentity:
    data = body["data"]
    values = (data["id"], data["email"], data["status"])

    if not all(isinstance(value, str) and value for value in values):
        raise TypeError("Identidade em formato invalido.")

    return UserIdentity(user_id=values[0], email=values[1], status=values[2])


def _log_failure(event: str, correlation_id: str | None, **fields: Any) -> None:
    """Registra a falha sem e-mail, identificador do usuario ou corpo da resposta."""

    logger.warning(
        "Falha na consulta ao Servico de Usuarios: event=%s correlation_id=%s %s",
        event,
        correlation_id,
        fields,
        extra={"event": event, "correlation_id": correlation_id, **fields},
    )
