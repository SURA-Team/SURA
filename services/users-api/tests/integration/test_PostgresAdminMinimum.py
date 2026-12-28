"""Minimo de administradores sob concorrencia, contra um PostgreSQL de verdade (TASK-USER-032).

A retirada do `admin` em `replace_user_roles` e a inativacao pegam a mesma trava global
(`user-inactivation`), para duas reducoes simultaneas de administradores nao deixarem menos
que `ADMIN_MINIMUM` ativos. Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco
vazio e descartavel, criado pelas migrations do Alembic.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import AdminMinimumError
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.infrastructure.database import (
    RoleModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_inactivation_repository import (
    PostgresInactivationRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 11, 5, 12, 0, tzinfo=UTC)
ADMINS = ("a1", "a2", "a3")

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
    session_factory = create_session_factory(engine)
    # Tres administradores ativos: o minimo (2) permite reduzir so um deles.
    with session_factory.begin() as session:
        session.add(RoleModel(code="recepcao", name="Recepção", protected=False))
        session.add_all(
            UserModel(id=user_id, email=f"{user_id}@exemplo.com", status="active")
            for user_id in ADMINS
        )
        session.flush()
        session.add_all(
            UserRoleModel(user_id=user_id, role_code=ADMIN_ROLE_CODE) for user_id in ADMINS
        )
    try:
        yield session_factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _active_admins(factory: sessionmaker[Session]) -> int:
    with factory() as session:
        return (
            session.scalar(
                select(func.count())
                .select_from(UserModel)
                .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
                .where(
                    UserModel.status == "active",
                    UserRoleModel.role_code == ADMIN_ROLE_CODE,
                )
            )
            or 0
        )


def _run(action: Callable[[], object], outcomes: list[object]) -> threading.Thread:
    def target() -> None:
        try:
            action()
            outcomes.append("ok")
        except Exception as error:  # noqa: BLE001 - o teste confere o tipo do erro.
            outcomes.append(error)

    thread = threading.Thread(target=target)
    thread.start()
    return thread


def _slow_commit(user_ids: tuple[str, ...]) -> None:
    # Segura a transacao aberta, como a chamada a Auth API antes do commit.
    time.sleep(1.0)


def test_DuasRetiradasSimultaneasDoAdminRespeitamOMinimo(factory) -> None:
    repository = PostgresAuthorizationRepository(factory)
    outcomes: list[object] = []

    first = _run(
        lambda: repository.replace_user_roles("a1", ["recepcao"], True, _slow_commit), outcomes
    )
    time.sleep(0.3)
    second = _run(
        lambda: repository.replace_user_roles("a2", ["recepcao"], True, lambda ids: None),
        outcomes,
    )
    first.join(10)
    second.join(10)

    assert outcomes.count("ok") == 1
    assert sum(isinstance(item, AdminMinimumError) for item in outcomes) == 1
    assert _active_admins(factory) == 2


def test_RetiradaDoAdminEInativacaoSimultaneasRespeitamOMinimo(factory) -> None:
    roles = PostgresAuthorizationRepository(factory)
    inactivation = PostgresInactivationRepository(factory)
    outcomes: list[object] = []

    removal = _run(
        lambda: roles.replace_user_roles("a2", ["recepcao"], True, _slow_commit), outcomes
    )
    time.sleep(0.3)
    inactivate = _run(lambda: inactivation.start("a1", "Desligamento", NOW), outcomes)
    removal.join(10)
    inactivate.join(10)

    assert outcomes.count("ok") == 1
    assert sum(isinstance(item, AdminMinimumError) for item in outcomes) == 1
    assert _active_admins(factory) == 2


def test_RetiradaDoAdminEsperaATravaGlobalSemSegurarALinhaDoUsuario(factory) -> None:
    # A inativacao pega a trava global e depois grava a linha do usuario. Se a retirada do
    # `admin` travasse a linha antes de pedir a trava global, as duas se esperariam (deadlock).
    repository = PostgresAuthorizationRepository(factory)
    outcomes: list[object] = []

    with factory.begin() as holder:
        holder.execute(select(func.pg_advisory_xact_lock(func.hashtext("user-inactivation"))))
        removal = _run(
            lambda: repository.replace_user_roles("a1", ["recepcao"], True, lambda ids: None),
            outcomes,
        )
        time.sleep(0.5)
        assert outcomes == []  # A retirada espera a trava global.

        holder.execute(text("SET LOCAL lock_timeout = '2s'"))
        holder.execute(text("UPDATE users SET status = status WHERE id = 'a1'"))

    removal.join(10)

    assert outcomes == ["ok"]
    assert _active_admins(factory) == 2
