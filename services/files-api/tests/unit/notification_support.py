"""Quarentena com pedido de envio de avisos, para os testes da SPEC-040 (D17 e D18).

Usada em SQLite (`tests/unit`) e em PostgreSQL (`tests/integration`): o repositorio e o
mesmo, so muda o banco.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from storage_fakes import InMemoryObjectStorage

from files_api.application.file_contents import FileContents
from files_api.application.file_notifications import notification_events
from files_api.application.orphan_cleanup import OrphanFileCleanup
from files_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from files_api.application.quarantine import QuarantineVerification
from files_api.domain.file import (
    PROFILE_LINK_TYPE,
    FileContentType,
    FileLink,
    FilePurpose,
    FileRecord,
    NewFile,
)
from files_api.infrastructure.content_validators import default_content_validators
from files_api.infrastructure.database.models import NotificationOutboxModel
from files_api.infrastructure.repositories import PostgresFileRepository
from files_api.infrastructure.scanning import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
BATCH_ID = "7d4f0a62-1b8e-4c55-9a3e-2f1c0d9b8e71"


@dataclass
class Clock:
    now: datetime = NOW

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


@dataclass
class RecordingSecurityEvents:
    events: list[object] = field(default_factory=list)

    def record(self, event: object) -> None:
        self.events.append(event)


@dataclass
class RecordingImmediatePublisher:
    """Guarda as chaves publicadas na hora e o que havia no pedido de envio naquele momento."""

    factory: sessionmaker[Session]
    calls: list[list[str]] = field(default_factory=list)
    staged_at_call: list[set[str]] = field(default_factory=list)

    def publish_now(self, event_keys: Sequence[str]) -> None:
        self.calls.append(list(event_keys))
        self.staged_at_call.append(set(outbox_events(self.factory)))


@dataclass
class NotifyingQuarantine:
    factory: sessionmaker[Session]
    repository: PostgresFileRepository
    verification: QuarantineVerification
    quarantine: InMemoryObjectStorage
    clock: Clock
    publisher: RecordingImmediatePublisher

    def upload(
        self,
        content: bytes,
        file_id: str = "file-1",
        purpose: FilePurpose = FilePurpose.GENERAL,
        name: str | None = "Escala de dezembro.jpg",
        upload_batch_id: str | None = BATCH_ID,
        content_type: FileContentType = FileContentType.JPEG,
    ) -> str:
        """Registro criado e envio concluido no bucket de quarentena, como pelo cliente."""

        self.repository.save(
            FileRecord.create(
                file_id=file_id,
                data=NewFile(
                    content_type=content_type,
                    size_bytes=len(content),
                    purpose=purpose,
                    name=name,
                    upload_batch_id=upload_batch_id,
                ),
                uploaded_by_id="user-1",
                now=self.clock(),
            )
        )
        self.quarantine.write(file_id, content, content_type.value)
        return file_id

    def link_profile(self, file_id: str = "file-1") -> None:
        self.repository.add_link(FileLink(file_id, PROFILE_LINK_TYPE, "user-1", self.clock()))

    def orphan_cleanup(self) -> OrphanFileCleanup:
        return OrphanFileCleanup(self.repository, self.quarantine, clock=self.clock)


def notifying_quarantine(
    factory: sessionmaker[Session],
    result: SimulatedScanResult = SimulatedScanResult.APPROVE,
    immediate: ImmediateNotificationPublishing | None = None,
) -> NotifyingQuarantine:
    repository = PostgresFileRepository(factory, notifications=notification_events)
    quarantine = InMemoryObjectStorage()
    clock = Clock()
    publisher = RecordingImmediatePublisher(factory)
    verification = QuarantineVerification(
        repository=repository,
        contents=FileContents(quarantine=quarantine, released=InMemoryObjectStorage()),
        validators=default_content_validators(),
        scanner=SimulatedMalwareScanner(result),
        security_events=RecordingSecurityEvents(),
        clock=clock,
        notifications=immediate or publisher,
    )
    return NotifyingQuarantine(factory, repository, verification, quarantine, clock, publisher)


def outbox_events(factory: sessionmaker[Session]) -> dict[str, dict]:
    """Pedidos de envio gravados, pela chave do evento."""

    with factory() as session:
        return {
            model.event_key: model.event
            for model in session.scalars(select(NotificationOutboxModel))
        }
