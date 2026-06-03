from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.pool import StaticPool

from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.domain.refresh_token import RefreshToken
from auth_api.domain.session import Session
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    AuditEventModel,
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    PostgresAuditRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
)


def test_AuditEventModelMapeiaDomainParaModelEModelParaDomain() -> None:
    event = _create_event()

    model = AuditEventModel.create(event)
    mapped_event = model.to_domain()

    assert model.event_id == "audit-001"
    assert model.event_type == AuditEventType.LOGIN_SUCCEEDED.value
    assert model.event_metadata == {"flow": "login"}
    assert mapped_event == event


def test_RecordEListEventsPersistemEventoSeguro() -> None:
    repository = _build_repository()
    event = _create_event()

    repository.record(event)
    events = repository.list_events()

    assert events == [event]
    assert events[0].metadata == {"flow": "login"}


def test_RecordRemoveMetadataSensivelAntesDePersistir() -> None:
    repository = _build_repository()
    event = _create_event(
        metadata={
            "flow": "login",
            "AccessToken": "access-token-bruto",
            "RefreshToken": "refresh-token-bruto",
            "token_hash": "hash-sensivel",
            "password": "senha-secreta",
            "password_hash": "password-hash-sensivel",
            "DATABASE_URL": "postgresql://user:password@db/sura",
            "JWT_SECRET": "jwt-secret",
            "REFRESH_SECRET": "refresh-secret",
            "Authorization": "Bearer access-token-bruto",
            "cookies": "session-cookie",
            "redis_key": "redis-chave",
        }
    )

    repository.record(event)
    persisted_event = repository.list_events()[0]
    serialized_event = repr(persisted_event)

    assert persisted_event.metadata == {"flow": "login"}
    assert "access-token-bruto" not in serialized_event
    assert "refresh-token-bruto" not in serialized_event
    assert "hash-sensivel" not in serialized_event
    assert "senha-secreta" not in serialized_event
    assert "password-hash-sensivel" not in serialized_event
    assert "postgresql://user:password@db/sura" not in serialized_event
    assert "jwt-secret" not in serialized_event
    assert "refresh-secret" not in serialized_event
    assert "session-cookie" not in serialized_event
    assert "redis-chave" not in serialized_event


def test_ListEventsRetornaNovasInstanciasParaEvitarMutacaoExterna() -> None:
    repository = _build_repository()
    repository.record(_create_event())

    events = repository.list_events()
    events.append(_create_event(EventId="audit-002"))

    assert len(events) == 2
    assert len(repository.list_events()) == 1


def test_RecordAceitaEventoSemUsuarioSessaoOuRefreshToken() -> None:
    repository = _build_repository()
    event = AuditEvent(
        event_id="audit-failed-login",
        event_type=AuditEventType.LOGIN_FAILED,
        reason="invalid_credentials",
        success=False,
        metadata={"flow": "login"},
        created_at=datetime(2026, 5, 29, 12, 0, tzinfo=UTC),
    )

    repository.record(event)
    persisted_event = repository.list_events()[0]

    assert persisted_event.user_id is None
    assert persisted_event.session_id is None
    assert persisted_event.refresh_token_id is None
    assert persisted_event.event_type == AuditEventType.LOGIN_FAILED


def _build_repository() -> PostgresAuditRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    PostgresUserRepository(session_factory).save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash="hash-seguro",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    PostgresSessionRepository(session_factory).save(_create_session())
    PostgresRefreshTokenRepository(session_factory).save(_create_refresh_token())

    return PostgresAuditRepository(session_factory)


def _create_session() -> Session:
    return Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=datetime(2026, 5, 29, 12, 0, tzinfo=UTC),
        session_ttl_seconds=3600,
        activity_prompt_after_seconds=2700,
    )


def _create_refresh_token() -> RefreshToken:
    return RefreshToken.create(
        refresh_token_id="refresh-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="a" * 64,
        issued_at=datetime(2026, 5, 29, 12, 0, tzinfo=UTC),
        refresh_token_ttl_seconds=86400,
        user_roles=("admin",),
    )


def _create_event(
    *,
    EventId: str = "audit-001",
    metadata: dict[str, object] | None = None,
) -> AuditEvent:
    return AuditEvent(
        event_id=EventId,
        event_type=AuditEventType.LOGIN_SUCCEEDED,
        user_id="user-001",
        session_id="session-001",
        refresh_token_id="refresh-001",
        reason="ok",
        success=True,
        metadata=metadata or {"flow": "login"},
        created_at=datetime(2026, 5, 29, 12, 0, tzinfo=UTC) + timedelta(seconds=1),
    )
