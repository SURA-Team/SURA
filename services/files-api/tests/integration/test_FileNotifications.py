"""Avisos do resultado da verificacao contra um PostgreSQL de verdade (SPEC-040).

T095 (cenarios 4.1 e 4.2) e T103 (cenario 5.1): o pedido de envio e gravado na mesma
transacao da mudanca do arquivo, o vinculo da foto de perfil e lido com a linha
bloqueada, e duas passagens da rotina ao mesmo tempo nao publicam o mesmo pedido.

Os testes so rodam com `FILES_TEST_POSTGRES_URL` apontando para um banco descartavel,
de quem roda o teste: cada teste recria o esquema `public` e sobe as migrations do
Alembic. Nao precisa de permissao para criar bancos, ao contrario de
`FILES_POSTGRES_URL`, de `test_PostgresIntegration.py`.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Iterator, Mapping, Sequence
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from image_samples import jpeg
from notification_support import BATCH_ID, NOW, notifying_quarantine, outbox_events
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationPublisher,
    NotificationRecipient,
    PublishHttpResponse,
)

from files_api.application.file_notifications import (
    FILE_REJECTED,
    FILE_RELEASED,
    PHOTO_REJECTED,
)
from files_api.application.notification_outbox import NotificationOutboxDispatcher
from files_api.domain.file import FilePurpose, FileRecord, FileStatus
from files_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.immediate_notification_publisher import (
    ImmediateNotificationPublisher,
)
from files_api.infrastructure.repositories import (
    PostgresFileRepository,
    PostgresNotificationOutbox,
)
from files_api.infrastructure.repositories.postgres_notification_outbox import (
    stage_notification,
)
from files_api.infrastructure.scanning import SimulatedScanResult

POSTGRES_URL = os.environ.get("FILES_TEST_POSTGRES_URL", "")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina FILES_TEST_POSTGRES_URL com um banco vazio e descartavel para rodar.",
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    """Banco limpo, com as migrations aplicadas do zero."""

    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    engine = create_database_engine(POSTGRES_URL)
    # O banco e de quem roda o teste: o esquema e recriado, e as migrations sobem do zero.
    # A descida das migrations recusa arquivos `chatAttachment` de um teste anterior.
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(config, "head")
    try:
        yield create_session_factory(engine)
    finally:
        engine.dispose()


class FakeNotificationsApi:
    def __init__(self) -> None:
        self.requests: list[list[dict[str, Any]]] = []
        self._lock = threading.Lock()

    def __call__(
        self,
        path: str,
        body: Mapping[str, Any],
        headers: Mapping[str, str],
        timeout: float,
    ) -> PublishHttpResponse:
        events = list(body["events"])
        with self._lock:
            self.requests.append(events)
        return PublishHttpResponse(
            202,
            {
                "success": True,
                "data": {
                    "results": [
                        {"eventKey": event["eventKey"], "outcome": "accepted"}
                        for event in events
                    ]
                },
            },
        )

    @property
    def published(self) -> list[str]:
        return [event["eventKey"] for request in self.requests for event in request]


# Cenarios 4.1 e 4.2


def test_LiberadoGravaOPedidoComOEnvioComoGrupo(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(jpeg())

    q.verification.verify("file-1")

    event = outbox_events(factory)["file-1:released"]
    assert event["type"] == FILE_RELEASED
    assert event["recipients"] == [{"userId": "user-1"}]
    assert event["groupKey"] == BATCH_ID
    assert event["params"] == {"fileName": "Escala de dezembro.jpg"}
    assert "actorId" not in event
    assert q.publisher.calls == [["file-1:released"]]


@pytest.mark.parametrize(
    "result", [SimulatedScanResult.REJECT, SimulatedScanResult.NO_RESPONSE]
)
def test_RecusadoPelaVarreduraOuPorPrazoGravaOPedido(
    factory: sessionmaker[Session], result: SimulatedScanResult
) -> None:
    q = notifying_quarantine(factory, result)
    q.upload(jpeg())
    q.verification.verify("file-1")
    if result is SimulatedScanResult.NO_RESPONSE:
        q.clock.advance(timedelta(minutes=16))
        q.verification.expire_pending_scans()

    event = outbox_events(factory)["file-1:rejected"]
    assert event["type"] == FILE_REJECTED
    assert set(event) == {
        "eventKey",
        "type",
        "occurredAt",
        "recipients",
        "itemId",
        "groupKey",
        "params",
    }


def test_ConteudoInvalidoGravaOPedido(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(b"nao e uma imagem")

    q.verification.verify("file-1")

    assert outbox_events(factory)["file-1:rejected"]["type"] == FILE_REJECTED


@pytest.mark.parametrize(
    "purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT]
)
def test_FotoDaPropriedadeEAnexoDoChatNaoGravamPedido(
    factory: sessionmaker[Session], purpose: FilePurpose
) -> None:
    q = notifying_quarantine(factory, SimulatedScanResult.REJECT)
    q.upload(jpeg(), purpose=purpose)

    q.verification.verify("file-1")

    assert q.repository.get_by_id("file-1").status is FileStatus.REMOVED
    assert outbox_events(factory) == {}


def test_LimpezaDeOrfaosNaoGravaPedido(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(jpeg())
    q.quarantine.objects.clear()
    q.clock.advance(timedelta(hours=25))

    assert list(q.orphan_cleanup().run().removed) == ["file-1"]
    assert outbox_events(factory) == {}


def test_PedidoEMudancaSaoUmaTransacaoSo(factory: sessionmaker[Session]) -> None:
    def notifications(
        previous: FileRecord, updated: FileRecord, linked: Any
    ) -> list[NotificationEvent]:
        good = NotificationEvent(
            event_key="file-1:released",
            type=FILE_RELEASED,
            occurred_at=NOW,
            recipients=(NotificationRecipient("user-1"),),
            item_id="file-1",
        )
        # A chave passa do tamanho da coluna: a gravacao falha depois do primeiro pedido.
        return [good, NotificationEvent(**{**_fields(good), "event_key": "x" * 200})]

    q = notifying_quarantine(factory)
    q.upload(jpeg())
    repository = PostgresFileRepository(factory, notifications=notifications)

    with pytest.raises(DBAPIError):
        repository.transition("file-1", lambda current: current.released(NOW))

    assert repository.get_by_id("file-1").status is FileStatus.QUARANTINED
    assert outbox_events(factory) == {}


# Cenario 5.1 (T103)


def test_FotoDePerfilVinculadaRecusadaGravaOAvisoDaFoto(
    factory: sessionmaker[Session],
) -> None:
    q = notifying_quarantine(factory, SimulatedScanResult.REJECT)
    q.upload(jpeg(), purpose=FilePurpose.PROFILE_PHOTO, name=None, upload_batch_id=None)
    q.link_profile()

    q.verification.verify("file-1")

    event = outbox_events(factory)["file-1:rejected"]
    assert event["type"] == PHOTO_REJECTED
    assert event["recipients"] == [{"userId": "user-1"}]
    assert event["itemId"] == "file-1"
    assert "params" not in event
    assert "groupKey" not in event


def test_FotoDePerfilSemVinculoNaoGravaAviso(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory, SimulatedScanResult.REJECT)
    q.upload(jpeg(), purpose=FilePurpose.PROFILE_PHOTO, name=None, upload_batch_id=None)

    q.verification.verify("file-1")

    assert q.repository.get_by_id("file-1").status is FileStatus.REMOVED
    assert outbox_events(factory) == {}


def test_FotoDePerfilVinculadaLiberadaNaoGravaAviso(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(jpeg(), purpose=FilePurpose.PROFILE_PHOTO, name=None, upload_batch_id=None)
    q.link_profile()

    q.verification.verify("file-1")

    assert q.repository.get_by_id("file-1").status is FileStatus.RELEASED
    assert outbox_events(factory) == {}


# Publicacao (D3 e SC-002)


def test_AvisoEPublicadoLogoDepoisDaMudanca(factory: sessionmaker[Session]) -> None:
    api = FakeNotificationsApi()
    dispatcher = NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(factory),
        publisher=NotificationPublisher(api),
        clock=lambda: NOW + timedelta(minutes=1),
    )
    q = notifying_quarantine(
        factory, immediate=ImmediateNotificationPublisher(dispatcher, env="test")
    )
    q.upload(jpeg())

    q.verification.verify("file-1")

    assert api.published == ["file-1:released"]
    assert outbox_events(factory) == {}


def test_DuasPassagensSimultaneasNaoRepetemOPedido(factory: sessionmaker[Session]) -> None:
    keys = [f"file-{index:03d}:released" for index in range(120)]
    with factory.begin() as session:
        for key in keys:
            stage_notification(
                session,
                NotificationEvent(
                    event_key=key,
                    type=FILE_RELEASED,
                    occurred_at=NOW,
                    recipients=(NotificationRecipient("user-1"),),
                    item_id=key.split(":")[0],
                    params={"fileName": "Escala.pdf"},
                ),
                NOW,
            )
    api = FakeNotificationsApi()
    start = threading.Barrier(2)
    errors: list[BaseException] = []

    class SlowPublisher:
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
                clock=lambda: NOW,
                batch_size=40,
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
    assert outbox_events(factory) == {}


def _fields(event: NotificationEvent) -> dict[str, Any]:
    return {
        "event_key": event.event_key,
        "type": event.type,
        "occurred_at": event.occurred_at,
        "recipients": event.recipients,
        "item_id": event.item_id,
    }
