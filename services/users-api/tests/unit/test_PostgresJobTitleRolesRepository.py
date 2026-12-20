from __future__ import annotations

import pytest
from sqlalchemy import event, select
from sqlalchemy.pool import StaticPool

from users_api.application.errors import InvalidFieldError
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    RoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_job_title_roles_repository import (
    PostgresJobTitleRolesRepository,
)


@pytest.fixture
def factory():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # O SQLite so confere FK com o pragma; o PostgreSQL sempre confere.
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="admin", name="Administrador", protected=True),
                RoleModel(code="recepcao", name="Recepção", protected=False),
            ]
        )
        session.flush()
        session.add(JobTitleRoleModel(job_title_id="jt-1", role_code="recepcao"))

    return factory


def test_InformaAProtecaoSoDosPerfisQueExistem(factory) -> None:
    repository = PostgresJobTitleRolesRepository(factory)

    assert repository.role_protection(["admin", "recepcao", "nao-existe"]) == {
        "admin": True,
        "recepcao": False,
    }


def test_PerfilRemovidoAntesDaGravacaoViraErroDeRolesENadaMuda(factory) -> None:
    # Ex.: a gestao de perfis apagou o perfil entre a validacao e a gravacao.
    repository = PostgresJobTitleRolesRepository(factory)

    with pytest.raises(InvalidFieldError) as error:
        repository.replace("jt-1", ["sumiu"])

    assert error.value.field == "roles"
    with factory() as session:
        stored = list(session.scalars(select(JobTitleRoleModel.role_code)))
    assert stored == ["recepcao"]
