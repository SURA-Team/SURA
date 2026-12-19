"""Cliente de `publishNotifications` (SPEC-040, T029; D3).

Lote de ate 100 eventos; o 202 devolve os aceitos; o 400 num lote isola o evento
invalido, reenviando um a um; 400 e 403 de um evento so sao definitivos; 401, 5xx e tempo
esgotado sao temporarios; o erro nao traz os `params`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import pytest

from sura_common.notifications import (
    NOTIFICATIONS_AUDIENCE,
    PUBLISH_PATH,
    EventPublishResult,
    NotificationEvent,
    NotificationPublisher,
    NotificationRecipient,
    PublishHttpResponse,
    PublishOutcome,
    PublishTransportError,
)
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

SECRET_PARAM = "marina.souza@exemplo.com"
OCCURRED_AT = datetime(2026, 12, 14, 12, 12, tzinfo=UTC)


def _event(key: str, **overrides: Any) -> NotificationEvent:
    values: dict[str, Any] = {
        "event_key": key,
        "type": "users.invitationCancelled",
        "occurred_at": OCCURRED_AT,
        "recipients": (NotificationRecipient("user-3"),),
        "item_id": "user-91",
        "actor_id": "user-7",
        "group_key": "operacao-1",
        "params": {"invitedEmail": SECRET_PARAM, "reason": "sector_inactivated"},
    }
    values.update(overrides)
    return NotificationEvent(**values)


def _accepted(
    body: Mapping[str, Any], outcome: str = "accepted"
) -> PublishHttpResponse:
    return PublishHttpResponse(
        202,
        {
            "success": True,
            "data": {
                "results": [
                    {"eventKey": event["eventKey"], "outcome": outcome}
                    for event in body["events"]
                ]
            },
        },
    )


def _error(status_code: int, code: str) -> PublishHttpResponse:
    return PublishHttpResponse(
        status_code,
        {
            "success": False,
            "error": {
                "code": code,
                "message": "Um ou mais campos são inválidos.",
                "details": {
                    "field": "events[0].params.invitedEmail",
                    "value": SECRET_PARAM,
                },
            },
        },
    )


@dataclass
class FakeNotifications:
    """Servico de Notificacoes de mentira: recusa com 400 o lote com um evento `invalido`."""

    responses: list[PublishHttpResponse | Exception] = field(default_factory=list)
    calls: list[tuple[str, dict[str, Any], dict[str, str], float]] = field(
        default_factory=list
    )

    def __call__(
        self,
        path: str,
        body: Mapping[str, Any],
        headers: Mapping[str, str],
        timeout: float,
    ) -> PublishHttpResponse:
        self.calls.append((path, dict(body), dict(headers), timeout))
        if self.responses:
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response
        if any(event["eventKey"].startswith("invalido") for event in body["events"]):
            return _error(400, "VALIDATION_ERROR")
        return _accepted(body)

    def batch_sizes(self) -> list[int]:
        return [len(body["events"]) for _, body, _, _ in self.calls]


def _assert_no_params(results: list[EventPublishResult]) -> None:
    assert SECRET_PARAM not in repr(results)


# Corpo do pedido


def test_corpo_em_camel_case_sem_campos_ausentes() -> None:
    event = _event(
        "k-1",
        occurred_at=datetime(2026, 12, 14, 9, 12, tzinfo=timezone(timedelta(hours=-3))),
        recipients=(
            NotificationRecipient("user-3"),
            NotificationRecipient("user-4", 2),
        ),
    )

    assert event.to_payload() == {
        "eventKey": "k-1",
        "type": "users.invitationCancelled",
        "occurredAt": "2026-12-14T12:12:00Z",
        "recipients": [{"userId": "user-3"}, {"userId": "user-4", "pendingCount": 2}],
        "itemId": "user-91",
        "actorId": "user-7",
        "groupKey": "operacao-1",
        "params": {"invitedEmail": SECRET_PARAM, "reason": "sector_inactivated"},
    }
    minimal = _event("k-2", actor_id=None, group_key=None, params={}).to_payload()
    assert set(minimal) == {"eventKey", "type", "occurredAt", "recipients", "itemId"}


def test_evento_guardado_volta_igual() -> None:
    event = _event("k-1", recipients=(NotificationRecipient("user-3", 4),))

    assert NotificationEvent.from_payload(event.to_payload()) == event


def test_data_sem_fuso_e_recusada() -> None:
    with pytest.raises(ValueError, match="fuso"):
        _event("k-1", occurred_at=datetime(2026, 12, 14, 12, 0)).to_payload()  # noqa: DTZ001


def test_envia_ao_caminho_do_contrato_com_correlacao_e_tempo_limite() -> None:
    notifications = FakeNotifications()

    NotificationPublisher(notifications).publish([_event("k-1")], "corr-1")

    [(path, _, headers, timeout)] = notifications.calls
    assert path == PUBLISH_PATH == "notifications/events"
    assert headers == {"X-Correlation-ID": "corr-1"}
    assert timeout == 3.0


# Lotes e 202


def test_lote_de_ate_100_eventos() -> None:
    notifications = FakeNotifications()
    events = [_event(f"k-{n}") for n in range(250)]

    results = NotificationPublisher(notifications).publish(events)

    assert notifications.batch_sizes() == [100, 100, 50]
    assert [result.event_key for result in results] == [
        event.event_key for event in events
    ]
    assert all(result.outcome is PublishOutcome.ACCEPTED for result in results)
    assert all(result.outcome.delivered for result in results)


def test_202_devolve_aceitos_e_repetidos() -> None:
    notifications = FakeNotifications(
        responses=[
            PublishHttpResponse(
                202,
                {
                    "success": True,
                    "data": {
                        "results": [
                            {"eventKey": "k-1", "outcome": "accepted"},
                            {"eventKey": "k-2", "outcome": "duplicate"},
                        ]
                    },
                },
            )
        ]
    )

    results = NotificationPublisher(notifications).publish(
        [_event("k-1"), _event("k-2")]
    )

    assert [result.outcome for result in results] == [
        PublishOutcome.ACCEPTED,
        PublishOutcome.DUPLICATE,
    ]
    assert all(result.outcome.delivered for result in results)


@pytest.mark.parametrize(
    "body",
    [
        None,
        {"data": {}},
        {"data": {"results": [{"eventKey": "k-1", "outcome": "accepted"}]}},
        {
            "data": {
                "results": [
                    {"eventKey": "k-2", "outcome": "accepted"},
                    {"eventKey": "k-1", "outcome": "accepted"},
                ]
            }
        },
        {
            "data": {
                "results": [
                    {"eventKey": "k-1", "outcome": "accepted"},
                    {"eventKey": "k-2", "outcome": "outro"},
                ]
            }
        },
    ],
    ids=[
        "sem-corpo",
        "sem-results",
        "faltando",
        "fora-de-ordem",
        "outcome-desconhecido",
    ],
)
def test_202_fora_do_contrato_repete_o_lote(body: Any) -> None:
    notifications = FakeNotifications(responses=[PublishHttpResponse(202, body)])

    results = NotificationPublisher(notifications).publish(
        [_event("k-1"), _event("k-2")]
    )

    assert all(result.outcome is PublishOutcome.RETRY for result in results)
    assert all(result.error_code == "invalid_response" for result in results)


# 400 e 403


def test_400_num_lote_isola_o_evento_invalido_reenviando_um_a_um() -> None:
    notifications = FakeNotifications()
    events = [_event("k-1"), _event("invalido-1"), _event("k-2")]

    results = NotificationPublisher(notifications).publish(events)

    assert notifications.batch_sizes() == [3, 1, 1, 1]
    assert [(r.event_key, r.outcome) for r in results] == [
        ("k-1", PublishOutcome.ACCEPTED),
        ("invalido-1", PublishOutcome.REJECTED),
        ("k-2", PublishOutcome.ACCEPTED),
    ]
    assert results[1].error_code == "VALIDATION_ERROR"
    assert results[1].status_code == 400
    _assert_no_params(results)


def test_400_de_um_evento_so_e_definitivo_sem_reenviar() -> None:
    notifications = FakeNotifications()

    [result] = NotificationPublisher(notifications).publish([_event("invalido-1")])

    assert notifications.batch_sizes() == [1]
    assert result.outcome is PublishOutcome.REJECTED
    assert not result.outcome.delivered
    _assert_no_params([result])


@pytest.mark.parametrize("size", [1, 3])
def test_403_e_definitivo(size: int) -> None:
    notifications = FakeNotifications(responses=[_error(403, "FORBIDDEN")])

    results = NotificationPublisher(notifications).publish(
        [_event(f"k-{n}") for n in range(size)]
    )

    assert notifications.batch_sizes() == [size]
    assert all(result.outcome is PublishOutcome.REJECTED for result in results)
    assert all(result.error_code == "FORBIDDEN" for result in results)


# Falhas temporarias


@pytest.mark.parametrize(
    ("response", "code"),
    [
        (_error(401, "AUTH_ACCESS_TOKEN_FAILED"), "AUTH_ACCESS_TOKEN_FAILED"),
        (_error(503, "SERVICE_UNAVAILABLE"), "SERVICE_UNAVAILABLE"),
        (PublishHttpResponse(500, "<html>erro</html>"), "invalid_response"),
        (PublishHttpResponse(502, None), "invalid_response"),
        (PublishTransportError(timeout=True), "timeout"),
        (PublishTransportError(), "network_error"),
    ],
    ids=["401", "503", "500-sem-envelope", "502", "tempo-esgotado", "rede"],
)
def test_falhas_temporarias_repetem(response: Any, code: str) -> None:
    notifications = FakeNotifications(responses=[response])

    results = NotificationPublisher(notifications).publish(
        [_event("k-1"), _event("k-2")]
    )

    assert notifications.batch_sizes() == [2]
    assert all(result.outcome is PublishOutcome.RETRY for result in results)
    assert all(result.error_code == code for result in results)
    _assert_no_params(results)


def test_codigo_de_erro_cabe_na_coluna() -> None:
    notifications = FakeNotifications(responses=[_error(503, "X" * 100)])

    [result] = NotificationPublisher(notifications).publish([_event("k-1")])

    assert result.error_code == "X" * 64


# Token de servico (ADR-031)


class FakeTokens:
    def __init__(self) -> None:
        self.audiences: list[str] = []
        self.error: ServiceTokenUnavailableError | None = None

    def __call__(self, body: Any, correlation_id: str | None) -> Any:
        if self.error is not None:
            raise self.error
        self.audiences.append(body["audience"])
        return {
            "data": {"serviceToken": f"token-{len(self.audiences)}", "expiresIn": 900}
        }


def _provider(tokens: FakeTokens) -> ServiceTokenProvider:
    return ServiceTokenProvider(
        service_id="usuarios",
        service_secret="segredo-de-teste-com-mais-de-32-caracteres",
        request_token=tokens,
        failure_backoff_seconds=0,
    )


def test_token_de_servico_para_notificacoes_vai_em_authorization() -> None:
    notifications = FakeNotifications()
    tokens = FakeTokens()

    NotificationPublisher(notifications, _provider(tokens)).publish(
        [_event("k-1")], "c-1"
    )

    assert notifications.calls[0][2]["Authorization"] == "Bearer token-1"
    assert tokens.audiences == [NOTIFICATIONS_AUDIENCE] == ["notificacoes"]


def test_401_descarta_o_token_e_a_proxima_tentativa_pede_outro() -> None:
    notifications = FakeNotifications(
        responses=[_error(401, "AUTH_ACCESS_TOKEN_FAILED")]
    )
    publisher = NotificationPublisher(notifications, _provider(FakeTokens()))

    publisher.publish([_event("k-1")])
    publisher.publish([_event("k-1")])

    assert [call[2]["Authorization"] for call in notifications.calls] == [
        "Bearer token-1",
        "Bearer token-2",
    ]


def test_token_indisponivel_repete_sem_chamar_o_servico() -> None:
    notifications = FakeNotifications()
    tokens = FakeTokens()
    tokens.error = ServiceTokenUnavailableError(status_code=503)

    [result] = NotificationPublisher(notifications, _provider(tokens)).publish(
        [_event("k-1")]
    )

    assert notifications.calls == []
    assert result.outcome is PublishOutcome.RETRY
    assert result.error_code == "service_token_unavailable"


@pytest.mark.parametrize(("batch_size", "timeout"), [(0, 3.0), (101, 3.0), (10, 0)])
def test_configuracao_invalida_e_recusada(batch_size: int, timeout: float) -> None:
    with pytest.raises(ValueError):
        NotificationPublisher(
            FakeNotifications(), batch_size=batch_size, timeout_seconds=timeout
        )


def test_sem_eventos_nao_chama_o_servico() -> None:
    notifications = FakeNotifications()

    assert NotificationPublisher(notifications).publish([]) == []
    assert notifications.calls == []
