"""Avisos do resultado da verificacao (SPEC-040, T095 e T103; cenarios 4.1, 4.2 e 5.1).

As regras de `file_notifications` e o caminho pela quarentena, com o repositorio SQL em
SQLite em memoria. O mesmo caminho contra o PostgreSQL esta em
`tests/integration/test_FileNotifications.py` (o nome
difere porque as pastas de teste nao sao pacotes).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from image_samples import jpeg
from notification_support import BATCH_ID, NOW, notifying_quarantine, outbox_events
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from files_api.application.file_notifications import (
    FILE_REJECTED,
    FILE_RELEASED,
    PHOTO_REJECTED,
    event_keys_for,
    notification_events,
)
from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
    RejectionReason,
)
from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.scanning import SimulatedScanResult

REASONS = {reason.value for reason in RejectionReason}


def _record(
    purpose: FilePurpose = FilePurpose.GENERAL,
    name: str | None = "Escala.pdf",
    upload_batch_id: str | None = BATCH_ID,
) -> FileRecord:
    return FileRecord.create(
        file_id="file-1",
        data=NewFile(
            content_type=FileContentType.PDF,
            size_bytes=1024,
            purpose=purpose,
            name=name,
            upload_batch_id=upload_batch_id,
        ),
        uploaded_by_id="user-1",
        now=NOW,
    )


def _never_linked() -> bool:
    raise AssertionError("o vinculo so e consultado para a foto de perfil recusada")


@pytest.fixture
def factory() -> sessionmaker[Session]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return create_session_factory(engine)


# Regras de `notification_events`


def test_ArquivoDaBibliotecaLiberadoGeraAvisoParaQuemEnviou() -> None:
    previous = _record()
    later = NOW + timedelta(minutes=2)

    [event] = notification_events(previous, previous.released(later), _never_linked)

    assert event.type == FILE_RELEASED
    assert event.event_key == "file-1:released"
    assert [recipient.user_id for recipient in event.recipients] == ["user-1"]
    assert event.item_id == "file-1"
    assert event.actor_id is None
    assert event.group_key == BATCH_ID
    assert dict(event.params) == {"fileName": "Escala.pdf"}
    assert event.occurred_at == later


def test_ArquivoDaBibliotecaRemovidoGeraAvisoDeRecusaSemOMotivo() -> None:
    previous = _record()

    [event] = notification_events(previous, previous.removed(NOW), _never_linked)

    assert event.type == FILE_REJECTED
    assert event.event_key == "file-1:rejected"
    payload = str(event.to_payload())
    assert not [reason for reason in REASONS if reason in payload]


def test_SemEnvioCadaArquivoEUmGrupo() -> None:
    previous = _record(upload_batch_id=None)

    [event] = notification_events(previous, previous.released(NOW), _never_linked)

    assert event.group_key is None
    assert "groupKey" not in event.to_payload()


def test_NomeLongoECortadoNoLimiteDoContrato() -> None:
    previous = replace(_record(), name="a" * 320)

    [event] = notification_events(previous, previous.released(NOW), _never_linked)

    assert len(event.params["fileName"]) == 300


@pytest.mark.parametrize(
    "purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT]
)
def test_FotoDaPropriedadeEAnexoDoChatNaoGeramAviso(purpose: FilePurpose) -> None:
    previous = _record(purpose=purpose)

    assert notification_events(previous, previous.released(NOW), _never_linked) == []
    assert notification_events(previous, previous.removed(NOW), _never_linked) == []


def test_MudancaDentroDaQuarentenaNaoGeraAviso() -> None:
    previous = _record()
    sent = previous.verified_and_sent_to_scan(1024, NOW)

    assert notification_events(previous, sent, _never_linked) == []


def test_ArquivoQueJaSaiuDaQuarentenaNaoGeraAviso() -> None:
    released = _record().released(NOW)

    assert notification_events(released, released.removed(NOW), _never_linked) == []


def test_FotoDePerfilVinculadaRecusadaGeraAvisoDaFoto() -> None:
    previous = _record(purpose=FilePurpose.PROFILE_PHOTO, name=None, upload_batch_id=None)

    [event] = notification_events(previous, previous.removed(NOW), lambda: True)

    assert event.type == PHOTO_REJECTED
    assert event.event_key == "file-1:rejected"
    assert [recipient.user_id for recipient in event.recipients] == ["user-1"]
    assert event.item_id == "file-1"
    assert event.group_key is None
    assert dict(event.params) == {}


def test_FotoDePerfilSemVinculoOuLiberadaNaoGeraAviso() -> None:
    previous = _record(purpose=FilePurpose.PROFILE_PHOTO, name=None)

    assert notification_events(previous, previous.removed(NOW), lambda: False) == []
    assert notification_events(previous, previous.released(NOW), _never_linked) == []


def test_ChavesDaPublicacaoImediata() -> None:
    record = _record()

    assert event_keys_for(record) == []
    assert event_keys_for(record.released(NOW)) == ["file-1:released"]
    assert event_keys_for(record.removed(NOW)) == ["file-1:rejected"]


# Pela quarentena, com o pedido gravado em `transition`


def test_LiberadoGravaOPedidoEPublicaNaHora(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(jpeg())

    q.verification.verify("file-1")

    events = outbox_events(factory)
    assert list(events) == ["file-1:released"]
    assert events["file-1:released"]["type"] == FILE_RELEASED
    assert events["file-1:released"]["groupKey"] == BATCH_ID
    # A publicacao imediata vem depois da mudanca confirmada, com o pedido ja gravado.
    assert q.publisher.calls == [["file-1:released"]]
    assert q.publisher.staged_at_call == [{"file-1:released"}]


@pytest.mark.parametrize(
    ("result", "advance"),
    [
        (SimulatedScanResult.REJECT, False),
        (SimulatedScanResult.NO_RESPONSE, True),
    ],
)
def test_RecusadoPelaVarreduraOuPorPrazoGravaOPedido(
    factory: sessionmaker[Session], result: SimulatedScanResult, advance: bool
) -> None:
    q = notifying_quarantine(factory, result)
    q.upload(jpeg())
    q.verification.verify("file-1")
    if advance:
        assert outbox_events(factory) == {}
        q.clock.advance(timedelta(minutes=16))
        assert q.verification.expire_pending_scans() == ["file-1"]

    events = outbox_events(factory)
    assert list(events) == ["file-1:rejected"]
    assert events["file-1:rejected"]["type"] == FILE_REJECTED
    assert q.publisher.calls == [["file-1:rejected"]]


def test_ConteudoInvalidoGravaOPedidoSemOMotivo(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(b"nao e uma imagem")

    report = q.verification.verify("file-1")

    assert report.reason is not None
    events = outbox_events(factory)
    assert list(events) == ["file-1:rejected"]
    assert report.reason.value not in str(events["file-1:rejected"])


@pytest.mark.parametrize(
    "purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT]
)
def test_FotoDaPropriedadeEAnexoDoChatNaoGravamPedido(
    factory: sessionmaker[Session], purpose: FilePurpose
) -> None:
    q = notifying_quarantine(factory)
    q.upload(jpeg(), purpose=purpose)

    q.verification.verify("file-1")

    assert q.repository.get_by_id("file-1").status is FileStatus.RELEASED
    assert outbox_events(factory) == {}
    # A chamada acontece, mas nao ha pedido com a chave.
    assert q.publisher.calls == [["file-1:released"]]


def test_LimpezaDeOrfaosNaoGravaPedido(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory)
    q.upload(jpeg())
    q.quarantine.objects.clear()
    q.clock.advance(timedelta(hours=25))

    assert list(q.orphan_cleanup().run().removed) == ["file-1"]

    assert outbox_events(factory) == {}
    assert q.publisher.calls == []


def test_FotoDePerfilVinculadaRecusadaGravaOPedidoDaFoto(
    factory: sessionmaker[Session],
) -> None:
    q = notifying_quarantine(factory, SimulatedScanResult.REJECT)
    q.upload(jpeg(), purpose=FilePurpose.PROFILE_PHOTO, name=None, upload_batch_id=None)
    q.link_profile()

    q.verification.verify("file-1")

    events = outbox_events(factory)
    assert list(events) == ["file-1:rejected"]
    assert events["file-1:rejected"]["type"] == PHOTO_REJECTED


def test_FotoDePerfilSemVinculoNaoGravaPedido(factory: sessionmaker[Session]) -> None:
    q = notifying_quarantine(factory, SimulatedScanResult.REJECT)
    q.upload(jpeg(), purpose=FilePurpose.PROFILE_PHOTO, name=None, upload_batch_id=None)

    q.verification.verify("file-1")

    assert outbox_events(factory) == {}
