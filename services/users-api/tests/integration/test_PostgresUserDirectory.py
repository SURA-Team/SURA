"""Leitura do telefone e de quem convidou, contra um PostgreSQL de verdade (SPEC-015).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes de contrato.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.invitation import Inviter
from users_api.domain.user_query import UserSearch
from users_api.infrastructure.database import (
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
SENT_AT = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
EXPIRES_AT = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


def _invited(user_id: str, invited_by: str) -> UserModel:
    return UserModel(
        id=user_id,
        email=f"{user_id}@exemplo.com",
        status="invited",
        invited_by=invited_by,
        invitation_sent_at=SENT_AT,
        invitation_expires_at=EXPIRES_AT,
    )


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    factory = create_session_factory(create_database_engine(POSTGRES_URL or ""))
    with factory.begin() as session:
        session.add_all(
            [
                UserModel(
                    id="user-adriana",
                    email="adriana.almeida@exemplo.com",
                    status="active",
                    first_name="Adriana",
                    last_name="Almeida",
                    phone="41999998888",
                ),
                UserModel(id="user-sem-nome", email="sem.nome@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add_all(
            [_invited("conv-joao", "user-adriana"), _invited("conv-bia", "user-sem-nome")]
        )
    yield factory
    command.downgrade(_alembic(), "base")


def test_TelefoneSaiNoDetalheENaLista(factory: sessionmaker[Session]) -> None:
    directory = PostgresUserDirectory(factory)

    record = directory.get("user-adriana")
    page = directory.list(UserSearch(), offset=0, limit=50)

    assert record is not None and record.phone == "41999998888"
    assert {item.user_id: item.phone for item in page.items} == {
        "user-adriana": "41999998888",
        "user-sem-nome": None,
        "conv-joao": None,
        "conv-bia": None,
    }


def test_QuemConvidouSemNomeSaiMarcadoComoEmail(factory: sessionmaker[Session]) -> None:
    directory = PostgresUserDirectory(factory)

    named = directory.get("conv-joao")
    nameless = directory.get("conv-bia")

    assert named is not None and nameless is not None
    assert named.inviter == Inviter("user-adriana", "Adriana Almeida", name_is_email=False)
    assert nameless.inviter == Inviter("user-sem-nome", "sem.nome@exemplo.com", name_is_email=True)
