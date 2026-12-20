from __future__ import annotations

from datetime import UTC, datetime

from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.infrastructure.repositories import InMemoryAuditRepository


def CriarEvento(EventId: str = "audit-001") -> AuditEvent:
    return AuditEvent(
        event_id=EventId,
        event_type=AuditEventType.LOGIN_SUCCEEDED,
        user_id="user-001",
        session_id="session-001",
        success=True,
        created_at=datetime(2026, 5, 22, 10, 0, tzinfo=UTC),
    )


def test_RecordEListEventsRetornamEventosRegistrados() -> None:
    repositorio = InMemoryAuditRepository()
    evento = CriarEvento()

    repositorio.record(evento)

    eventos = repositorio.list_events()

    assert eventos == [evento]


def test_ListEventsRetornaCopiaParaEvitarMutacaoExterna() -> None:
    repositorio = InMemoryAuditRepository()
    repositorio.record(CriarEvento())

    eventos = repositorio.list_events()
    eventos.append(CriarEvento("audit-002"))

    assert len(eventos) == 2
    assert len(repositorio.list_events()) == 1

