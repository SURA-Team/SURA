"""Pedido de envio de avisos do files-api, em SQLite em memoria (SPEC-040, T091; D3).

Os mesmos casos do users-api (T078). As passagens simultaneas sao exercitadas aqui pela
reserva: uma segunda passagem que roda enquanto a primeira publica nao encontra o
pedido. O bloqueio com `SKIP LOCKED`, que o SQLite ignora, esta no teste de integracao.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationPublisher,
    NotificationRecipient,
    PublishHttpResponse,
)

from files_api.application.notification_outbox import (
    CLAIM_LEASE,
    REJECTED_RETRY_DELAY,
    NotificationOutboxDispatcher,
)
from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.database.models import FileModel, NotificationOutboxModel
from files_api.infrastructure.repositories import PostgresNotificationOutbox
from files_api.infrastructure.repositories.postgres_notification_outbox import (
    stage_notification,
)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


@pytest.fixture
def factory() -> sessionmaker[Session]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return create_session_factory(engine)


class Clock:
    def __init__(self, now: datetime = NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


class FakeNotificationsApi:
    """Funcao de envio do `NotificationPublisher`; `invalid` recebe 400, sozinho ou no lote."""

    def __init__(self, status_code: int = 202, invalid: frozenset[str] = frozenset()) -> None:
        self.status_code = status_code
        self.invalid = invalid
        self.requests: list[list[str]] = []

    def __call__(
        self,
        path: str,
        body: Mapping[str, Any],
        headers: Mapping[str, str],
        timeout: float,
    ) -> PublishHttpResponse:
        assert path == "notifications/events"
        keys = [event["eventKey"] for event in body["events"]]
        self.requests.append(keys)
        if self.status_code != 202:
            return PublishHttpResponse(self.status_code, {"error": {"code": "INTERNAL_ERROR"}})
        if self.invalid.intersection(keys):
            return PublishHttpResponse(400, {"error": {"code": "VALIDATION_ERROR"}})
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
        type="files.fileReleased",
        occurred_at=NOW,
        recipients=(NotificationRecipient("user-1"),),
        item_id=key.split(":")[0],
        group_key="envio-1",
        params={"fileName": "Escala.pdf"},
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
    clock: Clock | None = None,
) -> NotificationOutboxDispatcher:
    return NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(factory),
        publisher=NotificationPublisher(api),
        clock=clock or Clock(),
    )


def test_PedidoEGravadoNaTransacaoDoFatoEDesfeitoComEla(
    factory: sessionmaker[Session],
) -> None:
    with pytest.raises(RuntimeError), factory.begin() as session:
        stage_notification(session, _event("file-1:released"), NOW)
        raise RuntimeError("falha depois de gravar")

    _stage(factory, "file-2:released")

    rows = _rows(factory)
    assert set(rows) == {"file-2:released"}
    assert rows["file-2:released"].event == _event("file-2:released").to_payload()
    assert rows["file-2:released"].attempts == 0


def test_AMesmaChaveNaoGravaOutroPedido(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released")
    _stage(factory, "file-1:released")

    assert list(_rows(factory)) == ["file-1:released"]


def test_PedidoAceitoEApagado(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released", "file-2:rejected")
    api = FakeNotificationsApi()

    report = _dispatcher(factory, api).run_pass()

    assert sorted(report.published) == ["file-1:released", "file-2:rejected"]
    assert len(api.requests) == 1
    assert _rows(factory) == {}


def test_PublicacaoImediataPegaSoAChaveDada(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released", "file-2:released")
    api = FakeNotificationsApi()

    report = _dispatcher(factory, api).publish_now(["file-2:released", "file-9:released"])

    assert report.published == ["file-2:released"]
    assert set(_rows(factory)) == {"file-1:released"}


def test_PedidoERepetidoDepoisDeFalha(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released")
    clock = Clock()
    api = FakeNotificationsApi(status_code=500)

    first = _dispatcher(factory, api, clock).run_pass()

    assert [failure.event_key for failure in first.retried] == ["file-1:released"]
    row = _rows(factory)["file-1:released"]
    assert (row.attempts, row.last_error) == (1, "INTERNAL_ERROR")

    clock.now = NOW + timedelta(seconds=4)
    _dispatcher(factory, api, clock).run_pass()
    assert len(api.requests) == 1

    clock.now = NOW + timedelta(seconds=5)
    api.status_code = 202
    assert _dispatcher(factory, api, clock).run_pass().published == ["file-1:released"]
    assert api.published == ["file-1:released", "file-1:released"]
    assert _rows(factory) == {}


def test_LoteComUmInvalidoEntregaOsOutros(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released", "file-2:invalido", "file-3:released")
    clock = Clock()
    api = FakeNotificationsApi(invalid=frozenset({"file-2:invalido"}))

    report = _dispatcher(factory, api, clock).run_pass()

    assert sorted(report.published) == ["file-1:released", "file-3:released"]
    assert [failure.event_key for failure in report.rejected] == ["file-2:invalido"]
    row = _rows(factory)["file-2:invalido"]
    assert (row.attempts, row.last_error) == (1, "VALIDATION_ERROR")
    assert row.next_attempt_at.replace(tzinfo=UTC) == NOW + REJECTED_RETRY_DELAY
    assert set(_rows(factory)) == {"file-2:invalido"}


def test_PedidoComMaisDe30DiasEApagadoSemPublicar(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released", now=NOW - timedelta(days=31))
    _stage(factory, "file-2:released", now=NOW - timedelta(days=29))
    api = FakeNotificationsApi()

    report = _dispatcher(factory, api).run_pass()

    assert report.purged == 1
    assert api.published == ["file-2:released"]
    assert _rows(factory) == {}


def test_PassagemQueRodaDuranteOutraNaoRepeteOPedido(
    factory: sessionmaker[Session],
) -> None:
    _stage(factory, "file-1:released", "file-2:released")
    api = FakeNotificationsApi()
    inner: list[list[str]] = []

    class ReentrantPublisher:
        """Roda a segunda passagem no meio da publicacao da primeira."""

        def __init__(self) -> None:
            self._inner = NotificationPublisher(api)

        def publish(
            self, events: Sequence[NotificationEvent], correlation_id: str | None = None
        ) -> list[EventPublishResult]:
            second = _dispatcher(factory, api).run_pass()
            inner.append(second.published)
            return self._inner.publish(events, correlation_id)

    NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(factory),
        publisher=ReentrantPublisher(),
        clock=Clock(),
    ).run_pass()

    assert inner == [[]]
    assert sorted(api.published) == ["file-1:released", "file-2:released"]
    assert _rows(factory) == {}


def test_ReservaVencidaDevolveOPedido(factory: sessionmaker[Session]) -> None:
    _stage(factory, "file-1:released")
    outbox = PostgresNotificationOutbox(factory)

    assert len(outbox.claim_due(NOW, NOW + CLAIM_LEASE, 10)) == 1
    assert outbox.claim_due(NOW + timedelta(seconds=59), NOW + CLAIM_LEASE, 10) == []
    assert len(outbox.claim_due(NOW + CLAIM_LEASE, NOW + 2 * CLAIM_LEASE, 10)) == 1


def test_TabelaDoPedidoNaoDependeDaTabelaDeArquivos(factory: sessionmaker[Session]) -> None:
    # O pedido nao tem chave estrangeira: sobrevive mesmo sem o arquivo no banco.
    _stage(factory, "file-inexistente:released")

    with factory() as session:
        assert session.scalars(select(FileModel)).all() == []
    assert set(_rows(factory)) == {"file-inexistente:released"}
