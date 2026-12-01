"""Aviso de situacao e lotacao ao Chat (`syncChatMember`, SPEC-022).

`PUT {base}/chat/members/{userId}` com o estado atual do colaborador. Timeout, ate 3
tentativas e circuit breaker (HLD 5.4, pesquisa da SPEC-022, R3); a operacao aplica o
estado, entao a retentativa e segura. A falha nunca sobe: vai para o log como
`chat_member_sync_failed`, com a correlacao e sem dado pessoal, e o Chat corrige a
diferenca no acesso e na reconciliacao.

Sem token de servico ate a SPEC-004 (ADR-031): `local` e `test` dispensam a credencial no
Chat, como nas demais rotas internas chamadas pelo users-api.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC
from typing import Any

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.ports.chat_member_sync import ChatMemberState
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from users_api.infrastructure.clients.files_api_profile_photo_links import (
    _encode_path_segment,
)

MEMBER_PATH = "chat/members/{user_id}"
SYNC_FAILED_EVENT = "chat_member_sync_failed"


class ChatApiMemberSync:
    """Cliente HTTP sincrono de `syncChatMember`, compartilhado pelo servico."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 2,
        env: str = "local",
        logger: logging.Logger | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env
        self._logger = logger or _json_stdout_logger(DEPENDENCY_LOGGER_NAME)

    def sync(self, state: ChatMemberState, correlation_id: str | None) -> None:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError:
            self._log_failure("circuit_open", correlation_id, attempts=0)
            return

        headers: dict[str, str] = {}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        path = MEMBER_PATH.format(user_id=_encode_path_segment(state.user_id))
        body = _body(state)

        attempts = 0
        status_code: int | None = None
        error_type: str | None = None
        while attempts <= self._max_retries:
            attempts += 1
            try:
                response = self._client.put(path, json=body, headers=headers)
            except httpx.HTTPError as exc:
                status_code, error_type = None, type(exc).__name__
                if isinstance(exc, httpx.TransportError):
                    continue
                break

            status_code, error_type = response.status_code, None
            if httpx.codes.is_success(status_code):
                self._circuit_breaker.record_success()
                return
            if status_code < 500:
                # O Chat respondeu e recusou (400 ou 401): repetir nao muda o resultado.
                break

        if status_code is not None and status_code < 500:
            # Resposta do Chat nao conta como indisponibilidade no circuito.
            self._circuit_breaker.record_success()
            self._log_failure("http_status", correlation_id, attempts, statusCode=status_code)
        elif status_code is not None:
            self._circuit_breaker.record_failure()
            self._log_failure("http_status", correlation_id, attempts, statusCode=status_code)
        else:
            self._circuit_breaker.record_failure()
            self._log_failure("network_error", correlation_id, attempts, errorType=error_type)

    def _log_failure(
        self, reason: str, correlation_id: str | None, attempts: int, **fields: Any
    ) -> None:
        """Log JSON em camelCase (ADR-010), sem dado pessoal: nem o usuario, nem a
        propriedade, nem nome, e-mail, telefone ou token. A correlacao liga o registro a
        operacao e a auditoria dela."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha no aviso de situacao e lotacao ao Chat",
            eventType=SYNC_FAILED_EVENT,
            dependency="chat-api",
            reason=reason,
            attempts=attempts,
            correlationId=correlation_id,
            **fields,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))


def _body(state: ChatMemberState) -> dict[str, Any]:
    effective_at = state.effective_at.astimezone(UTC).isoformat().replace("+00:00", "Z")

    return {
        "status": state.status.value,
        "propertyId": state.property_id,
        "effectiveAt": effective_at,
    }
