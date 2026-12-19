"""Pedido de envio de avisos contra um PostgreSQL de verdade (SPEC-040, T078; D3).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.

A publicacao usa o `NotificationPublisher` do sura-common com uma funcao de envio falsa:
o que se confere aqui e o pedido de envio, da gravacao na transacao do fato ate o 202.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Iterator, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationPublisher,
    NotificationRecipient,
    PublishHttpResponse,
)

from users_api.application.notification_outbox import (
    CLAIM_LEASE,
    REJECTED_RETRY_DELAY,
    NotificationOutboxDispatcher,
)
from users_api.infrastructure.database import (
    NotificationOutboxModel,
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutbox,
    stage_notification,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield create_session_factory(engine)
    finally:
        engine.dispose()


class Clock:
    def __init__(self, now: datetime = NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


class FakeNotificationsApi:
    """Funcao de envio do `NotificationPublisher`: guarda os pedidos e responde.

    `invalid` recebe 400 quando vai sozinho, e o lote que o contem tambem: o contrato e
    tudo ou nada.
    """

    def __init__(self, status_code: int = 202, invalid: frozenset[str] = frozenset()) -> None:
        self.status_code = status_code
        self.invalid = invalid
        self.requests: list[list[str]] = []
        self._lock = threading.Lock()

    def __call__(
        self,
        path: str,
        body: Mapping[str, Any],
        headers: Mapping[str, str],
        timeout: float,
    ) -> PublishHttpResponse:
        keys = [event["eventKey"] for event in body["events"]]
        with self._lock:
            self.requests.append(keys)
        if self.status_code != 202:
            return PublishHttpResponse(self.status_code, {"error": {"code": "INTERNAL_ERROR"}})
        if self.invalid.intersection(keys):
            return PublishHttpResponse(
                400,
                {"success": False, "error": {"code": "VALIDATION_ERROR", "details": {}}},
            )
        return PublishHttpResponse(
            202,
            {
                "success": True,
                "data": {
                    "results": [{"eventKey": key, "outcome": "accepted"} for key in keys]
                },
            },
        )

    @property
    def published(self) -> list[str]:
        return [key for request in self.requests for key in request]


def _event(key: str) -> NotificationEvent:
    return NotificationEvent(
        event_key=key,
        type="users.invitationCancelled",
        occurred_at=NOW,
        recipients=(NotificationRecipient("quem-convidou"),),
        item_id="convidado",
        actor_id="quem-inativou",
        group_key="operacao-1",
        params={"invitedEmail": "convidado@exemplo.com", "reason": "sector_inactivated"},
    )


def _stage(factory: sessionmaker[Session], *keys: str, now: datetime = NOW) -> None:
    with factory.begin() as session:
        for key in keys:
            stage_notification(session, _event(key), now)


def _rows(factory: sessionmaker[Session]) -> dict[str, NotificationOutboxModel]:
    with factory() as session:
        return {
            model.event_key: model
            for model in session.scalars(select(NotificationOutboxModel))
        }


def _dispatcher(
    factory: sessionmaker[Session],
    api: FakeNotificationsApi,
    clock: Clock,
) -> NotificationOutboxDispatcher:
    return NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(factory),
        publisher=NotificationPublisher(api),
        clock=clock,
    )


def test_PedidoEGravadoNaTransacaoDoFatoEDesfeitoComEla(
    factory: sessionmaker[Session],
) -> None:
    with pytest.raises(RuntimeError), factory.begin() as session:
        session.add(UserModel(id="desfeito", email="desfeito@exemplo.com", status="invited"))
        stage_notification(session, _event("evento-desfeito"), NOW)
        raise RuntimeError("falha depois de gravar")

    with factory.begin() as session:
        session.add(UserModel(id="gravado", email="gravado@exemplo.com", status="invited"))
        stage_notification(session, _event("evento-gravado"), NOW)

    rows = _rows(factory)
    assert set(rows) == {"evento-gravado"}
    row = rows["evento-gravado"]
    assert row.attempts == 0
    assert row.last_error is None
    assert row.event == _event("evento-gravado").to_payload()


def test_AMesmaChaveNaoGravaOutroPedido(factory: sessionmaker[Session]) -> None:
    _stage(factory, "evento-1")
    _stage(factory, "evento-1")

    assert list(_rows(factory)) == ["evento-1"]


def test_PedidoAceitoEApagado(factory: sessionmaker[Session]) -> None:
    _stage(factory, "evento-1", "evento-2")
    api = FakeNotificationsApi()

    report = _dispatcher(factory, api, Clock()).run_pass()

    assert sorted(report.published) == ["evento-1", "evento-2"]
    assert [sorted(keys) for keys in api.requests] == [["evento-1", "evento-2"]]
    assert _rows(factory) == {}


def test_PedidoEPublicadoNaHoraSoPelaChave(factory: sessionmaker[Session]) -> None:
    _stage(factory, "evento-1", "evento-2")
    api = FakeNotificationsApi()

    report = _dispatcher(factory, api, Clock()).publish_now(["evento-2"])

    assert report.published == ["evento-2"]
    assert set(_rows(factory)) == {"evento-1"}


def test_PedidoERepetidoDepoisDeFalhaComAMesmaChave(factory: sessionmaker[Session]) -> None:
    _stage(factory, "evento-1")
    clock = Clock()
    api = FakeNotificationsApi(status_code=503)

    first = _dispatcher(factory, api, clock).run_pass()

    assert [failure.event_key for failure in first.retried] == ["evento-1"]
    row = _rows(factory)["evento-1"]
    assert row.attempts == 1
    assert row.last_error == "INTERNAL_ERROR"
    assert row.next_attempt_at == NOW + timedelta(seconds=5)

    # Antes da espera, nada sai.
    clock.now = NOW + timedelta(seconds=4)
    assert _dispatcher(factory, api, clock).run_pass().retried == []
    assert len(api.requests) == 1

    clock.now = NOW + timedelta(seconds=5)
    api.status_code = 202
    second = _dispatcher(factory, api, clock).run_pass()

    assert second.published == ["evento-1"]
    assert api.requests == [["evento-1"], ["evento-1"]]
    assert _rows(factory) == {}


def test_LoteComUmInvalidoEntregaOsOutrosEGuardaOInvalido(
    factory: sessionmaker[Session],
) -> None:
    _stage(factory, "evento-1", "evento-invalido", "evento-3")
    api = FakeNotificationsApi(invalid=frozenset({"evento-invalido"}))

    report = _dispatcher(factory, api, Clock()).run_pass()

    assert sorted(report.published) == ["evento-1", "evento-3"]
    assert [failure.event_key for failure in report.rejected] == ["evento-invalido"]
    # O lote inteiro e recusado, e os eventos vao um a um.
    assert sorted(api.requests[0]) == ["evento-1", "evento-3", "evento-invalido"]
    assert sorted(api.requests[1:]) == [["evento-1"], ["evento-3"], ["evento-invalido"]]

    rows = _rows(factory)
    assert set(rows) == {"evento-invalido"}
    assert rows["evento-invalido"].attempts == 1
    assert rows["evento-invalido"].last_error == "VALIDATION_ERROR"
    assert rows["evento-invalido"].next_attempt_at == NOW + REJECTED_RETRY_DELAY


def test_PedidoComMaisDe30DiasEApagadoSemPublicar(factory: sessionmaker[Session]) -> None:
    _stage(factory, "evento-antigo", now=NOW - timedelta(days=31))
    _stage(factory, "evento-recente", now=NOW - timedelta(days=29))
    api = FakeNotificationsApi()

    report = _dispatcher(factory, api, Clock()).run_pass()

    assert report.purged == 1
    assert api.published == ["evento-recente"]
    assert _rows(factory) == {}


def test_PedidoReservadoNaoVoltaAntesDoFimDaReserva(factory: sessionmaker[Session]) -> None:
    _stage(factory, "evento-1")
    outbox = PostgresNotificationOutbox(factory)

    claimed = outbox.claim_due(NOW, NOW + CLAIM_LEASE, 10)

    assert [entry.event.event_key for entry in claimed] == ["evento-1"]
    assert outbox.claim_due(NOW + timedelta(seconds=59), NOW + CLAIM_LEASE, 10) == []
    # Quem reservou caiu: o pedido volta depois da reserva.
    again = outbox.claim_due(NOW + CLAIM_LEASE, NOW + 2 * CLAIM_LEASE, 10)
    assert [entry.event.event_key for entry in again] == ["evento-1"]


def test_DuasPassagensSimultaneasNaoRepetemOPedido(factory: sessionmaker[Session]) -> None:
    keys = [f"evento-{index:03d}" for index in range(150)]
    _stage(factory, *keys)
    api = FakeNotificationsApi()
    start = threading.Barrier(2)
    errors: list[BaseException] = []

    class SlowPublisher:
        """Segura a publicacao para as duas passagens se cruzarem."""

        def __init__(self) -> None:
            self._inner = NotificationPublisher(api)

        def publish(
            self, events: Sequence[NotificationEvent], correlation_id: str | None = None
        ) -> list[EventPublishResult]:
            threading.Event().wait(0.2)
            return self._inner.publish(events, correlation_id)

    def run() -> None:
        try:
            start.wait(5)
            NotificationOutboxDispatcher(
                outbox=PostgresNotificationOutbox(factory),
                publisher=SlowPublisher(),
                clock=Clock(),
                batch_size=50,
            ).run_pass()
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    assert errors == []
    assert sorted(api.published) == keys
    assert _rows(factory) == {}
