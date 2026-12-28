"""Data de que conta a guarda, em SQLite (SPEC-036, T081; D24 e ADR-046).

Nome diferente do teste de integracao, `test_purge_expired.py`, porque o pytest nao coleta
dois modulos com o mesmo nome.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.database import Base, create_session_factory
from tasks_api.infrastructure.database.models import TaskModel
from tasks_api.jobs.purge_expired import ExpiredTaskPurge

NOW = datetime(2031, 12, 8, 3, 0, tzinfo=UTC)
EXPIRED = NOW - timedelta(days=5 * 365 + 10)
RECENT = NOW - timedelta(days=5 * 365 - 10)


@pytest.fixture
def factory() -> Iterator[sessionmaker[Session]]:
    engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield create_session_factory(engine)
    engine.dispose()


def _add(
    factory: sessionmaker[Session],
    title: str,
    *,
    completed_at: datetime | None = None,
    deleted_at: datetime | None = None,
) -> None:
    with factory.begin() as session:
        session.add(
            TaskModel(
                title=title,
                status="done" if completed_at else "todo",
                created_by="ana",
                assignee_id="ana",
                idempotency_key=str(uuid.uuid4()),
                created_at=EXPIRED - timedelta(days=30),
                updated_at=EXPIRED,
                completed_at=completed_at,
                deleted_at=deleted_at,
                deletion_reason="deleted_by_creator" if deleted_at else None,
            )
        )


def test_a_excluida_conta_da_exclusao_mesmo_concluida_antes(
    factory: sessionmaker[Session],
) -> None:
    _add(factory, "aberta")
    _add(factory, "concluida vencida", completed_at=EXPIRED)
    _add(factory, "concluida recente", completed_at=RECENT)
    _add(factory, "conclusao vencida, exclusao recente", completed_at=EXPIRED, deleted_at=RECENT)
    _add(
        factory,
        "exclusao vencida",
        completed_at=EXPIRED - timedelta(days=1),
        deleted_at=EXPIRED,
    )
    _add(factory, "excluida aberta e vencida", deleted_at=EXPIRED)

    report = ExpiredTaskPurge(
        factory, InMemoryAuditTrail(), retention_years=5, now=lambda: NOW
    ).run(None)

    with factory() as session:
        remaining = set(session.execute(select(TaskModel.title)).scalars())
    assert remaining == {"aberta", "concluida recente", "conclusao vencida, exclusao recente"}
    assert report.purged == 3
