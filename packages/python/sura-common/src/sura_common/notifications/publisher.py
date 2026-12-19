"""Cliente de `publishNotifications`, do Servico de Notificacoes (SPEC-040, D3).

Os modulos emissores gravam o pedido de envio no proprio banco, na transacao do fato, e o
repetem ate o 202. Este cliente monta o corpo, pede o token de servico do ADR-031 para
`notificacoes`, envia em lotes de ate 100 eventos e diz, evento a evento, o que fazer com
o pedido:

- `accepted` e `duplicate`: entregue; o pedido sai da tabela;
- `rejected`: erro de programacao (HTTP 400 ou 403 de um evento so); o pedido fica, com o
  codigo do erro, e passa a repetir devagar;
- `retry`: falha temporaria (401, 5xx, tempo esgotado, rede ou token indisponivel).

O contrato e tudo ou nada: um evento invalido recusa o lote inteiro com 400. Nesse caso o
cliente reenvia o lote um a um, para o invalido nao prender os outros.

A chamada HTTP fica com o servico, como a leitura do JWK Set no verificador: ele injeta a
funcao que envia o pedido, com o tempo limite recebido. A tabela e o repositorio ficam em
cada servico, porque `packages/` nao acessa banco (constituicao, III). O resultado nunca
traz os `params` nem o corpo da resposta: so o codigo do erro.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError
from sura_common.tracing import CORRELATION_ID_HEADER

# Relativo: a URL-base do Servico de Notificacoes ja termina em `/api/v1` (ADR-012).
PUBLISH_PATH = "notifications/events"
# Identificador do Servico de Notificacoes, o `aud` do token de servico (ADR-031).
NOTIFICATIONS_AUDIENCE = "notificacoes"
# Limite do contrato (`PublishNotificationsInput.events`).
MAX_EVENTS_PER_REQUEST = 100
DEFAULT_TIMEOUT_SECONDS = 3.0
AUTHORIZATION_HEADER = "Authorization"

# Codigos guardados em `notification_outbox.last_error` (ate 64 caracteres, sem conteudo).
ERROR_TIMEOUT = "timeout"
ERROR_NETWORK = "network_error"
ERROR_SERVICE_TOKEN = "service_token_unavailable"
ERROR_INVALID_RESPONSE = "invalid_response"


class PublishOutcome(StrEnum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    REJECTED = "rejected"
    RETRY = "retry"

    @property
    def delivered(self) -> bool:
        """O Servico de Notificacoes ja tem o evento: o pedido de envio pode sair."""

        return self in {PublishOutcome.ACCEPTED, PublishOutcome.DUPLICATE}


@dataclass(frozen=True, slots=True)
class NotificationRecipient:
    user_id: str
    # So no tipo que nao entra na central, quando quem conta e o modulo (D7).
    pending_count: int | None = None


@dataclass(frozen=True, slots=True)
class NotificationEvent:
    """`NotificationEvent` do contrato de Notificacoes."""

    event_key: str
    type: str
    occurred_at: datetime
    recipients: Sequence[NotificationRecipient]
    item_id: str
    actor_id: str | None = None
    group_key: str | None = None
    params: Mapping[str, str] = field(default_factory=dict)

    def to_payload(self) -> dict[str, Any]:
        """O evento em camelCase (ADR-010), sem os campos ausentes."""

        payload: dict[str, Any] = {
            "eventKey": self.event_key,
            "type": self.type,
            "occurredAt": _iso_utc(self.occurred_at),
            "recipients": [
                _recipient_payload(recipient) for recipient in self.recipients
            ],
            "itemId": self.item_id,
        }
        if self.actor_id is not None:
            payload["actorId"] = self.actor_id
        if self.group_key is not None:
            payload["groupKey"] = self.group_key
        if self.params:
            payload["params"] = dict(self.params)
        return payload

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> NotificationEvent:
        """O inverso de `to_payload`: le o evento guardado em `notification_outbox.event`."""

        return cls(
            event_key=payload["eventKey"],
            type=payload["type"],
            occurred_at=datetime.fromisoformat(payload["occurredAt"]),
            recipients=tuple(
                NotificationRecipient(item["userId"], item.get("pendingCount"))
                for item in payload["recipients"]
            ),
            item_id=payload["itemId"],
            actor_id=payload.get("actorId"),
            group_key=payload.get("groupKey"),
            params=dict(payload.get("params") or {}),
        )


@dataclass(frozen=True, slots=True)
class EventPublishResult:
    """O que aconteceu com um evento; `error_code` so traz o codigo, nunca conteudo."""

    event_key: str
    outcome: PublishOutcome
    error_code: str | None = None
    status_code: int | None = None


@dataclass(frozen=True, slots=True)
class PublishHttpResponse:
    """Resposta HTTP devolvida pela funcao de envio do servico."""

    status_code: int
    body: Any = None


class PublishTransportError(Exception):
    """Falha de rede ou tempo esgotado na funcao de envio do servico.

    `timeout` diz se foi o tempo limite. A mensagem nao traz o corpo do pedido.
    """

    def __init__(self, *, timeout: bool = False) -> None:
        super().__init__("Falha ao chamar o Servico de Notificacoes.")
        self.timeout = timeout


SendPublishRequest = Callable[
    [str, Mapping[str, Any], Mapping[str, str], float], PublishHttpResponse
]
"""Envia `POST` ao caminho relativo, com o corpo JSON, os cabecalhos e o tempo limite em
segundos. Devolve a resposta, qualquer que seja o status; a falha de rede ou o tempo
esgotado levantam `PublishTransportError`."""


class NotificationPublisher:
    """Publica eventos em `publishNotifications` e devolve um resultado por evento."""

    def __init__(
        self,
        send: SendPublishRequest,
        service_tokens: ServiceTokenProvider | None = None,
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        batch_size: int = MAX_EVENTS_PER_REQUEST,
    ) -> None:
        if not 1 <= batch_size <= MAX_EVENTS_PER_REQUEST:
            raise ValueError(
                f"O lote deve ter de 1 a {MAX_EVENTS_PER_REQUEST} eventos."
            )
        if timeout_seconds <= 0:
            raise ValueError("O tempo limite deve ser positivo.")

        self._send = send
        self._service_tokens = service_tokens
        self._timeout_seconds = timeout_seconds
        self._batch_size = batch_size

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]:
        """Publica os eventos em lotes; os resultados vem na ordem recebida."""

        results: list[EventPublishResult] = []
        for start in range(0, len(events), self._batch_size):
            batch = list(events[start : start + self._batch_size])
            results.extend(
                self._publish_batch(batch, correlation_id, split_on_400=True)
            )
        return results

    def _publish_batch(
        self,
        batch: list[NotificationEvent],
        correlation_id: str | None,
        *,
        split_on_400: bool,
    ) -> list[EventPublishResult]:
        try:
            headers = self._headers(correlation_id)
        except ServiceTokenUnavailableError as exc:
            return _all(
                batch, PublishOutcome.RETRY, ERROR_SERVICE_TOKEN, exc.status_code
            )

        body = {"events": [event.to_payload() for event in batch]}
        try:
            response = self._send(PUBLISH_PATH, body, headers, self._timeout_seconds)
        except PublishTransportError as exc:
            code = ERROR_TIMEOUT if exc.timeout else ERROR_NETWORK
            return _all(batch, PublishOutcome.RETRY, code)

        status_code = response.status_code
        if status_code == 202:
            return _accepted(batch, response.body)

        if status_code == 400:
            if split_on_400 and len(batch) > 1:
                # Tudo ou nada: reenviado um a um, o invalido nao prende os outros (D3).
                results: list[EventPublishResult] = []
                for event in batch:
                    results.extend(
                        self._publish_batch([event], correlation_id, split_on_400=False)
                    )
                return results
            return _all(batch, PublishOutcome.REJECTED, _error_code(response.body), 400)

        if status_code == 403:
            # Consumidor fora da lista ou tipo de outro modulo: erro de programacao.
            return _all(batch, PublishOutcome.REJECTED, _error_code(response.body), 403)

        if status_code == 401 and self._service_tokens is not None:
            # Token recusado pelo destino: sai do cache, e a proxima tentativa pede outro.
            self._service_tokens.invalidate(NOTIFICATIONS_AUDIENCE)

        return _all(
            batch, PublishOutcome.RETRY, _error_code(response.body), status_code
        )

    def _headers(self, correlation_id: str | None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        if self._service_tokens is not None:
            token = self._service_tokens.token_for(
                NOTIFICATIONS_AUDIENCE, correlation_id
            )
            headers[AUTHORIZATION_HEADER] = f"Bearer {token}"
        return headers


def _accepted(batch: list[NotificationEvent], body: Any) -> list[EventPublishResult]:
    """Le `results` do 202, na ordem do pedido; fora do contrato, repete o lote."""

    try:
        items = body["data"]["results"]
        if not isinstance(items, list) or len(items) != len(batch):
            raise ValueError("results fora do contrato.")
        results = []
        for event, item in zip(batch, items, strict=True):
            if item["eventKey"] != event.event_key:
                raise ValueError("results fora da ordem do pedido.")
            results.append(
                EventPublishResult(event.event_key, PublishOutcome(item["outcome"]))
            )
    except (KeyError, TypeError, ValueError):
        return _all(batch, PublishOutcome.RETRY, ERROR_INVALID_RESPONSE, 202)

    if any(not result.outcome.delivered for result in results):
        return _all(batch, PublishOutcome.RETRY, ERROR_INVALID_RESPONSE, 202)
    return results


def _all(
    batch: list[NotificationEvent],
    outcome: PublishOutcome,
    error_code: str | None,
    status_code: int | None = None,
) -> list[EventPublishResult]:
    return [
        EventPublishResult(event.event_key, outcome, error_code, status_code)
        for event in batch
    ]


def _error_code(body: Any) -> str:
    """O `error.code` do envelope, ou `http_<status>` sem ele. Nunca os `details`."""

    try:
        code = body["error"]["code"]
    except (KeyError, TypeError):
        return ERROR_INVALID_RESPONSE
    if not isinstance(code, str) or not code:
        return ERROR_INVALID_RESPONSE
    return code[:64]


def _recipient_payload(recipient: NotificationRecipient) -> dict[str, Any]:
    payload: dict[str, Any] = {"userId": recipient.user_id}
    if recipient.pending_count is not None:
        payload["pendingCount"] = recipient.pending_count
    return payload


def _iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("occurred_at precisa de fuso horario.")
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
