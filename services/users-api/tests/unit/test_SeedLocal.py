from __future__ import annotations

import pytest
from sqlalchemy import func, select
from sqlalchemy.pool import StaticPool

from users_api.domain.user import UserStatus
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.seed_local import LOCAL_USERS, seed_local_users
from users_api.settings import UsersSettings

LOCAL = UsersSettings(sura_env="local")


@pytest.fixture
def factory():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    return create_session_factory(engine)


def _count(factory) -> int:
    with factory() as session:
        return session.scalar(select(func.count()).select_from(UserModel))


def test_CargaERepetivelSemDuplicar(factory) -> None:
    assert seed_local_users(LOCAL, factory) == len(LOCAL_USERS)
    assert seed_local_users(LOCAL, factory) == 0
    assert _count(factory) == len(LOCAL_USERS)


def test_EmailJaExistenteComOutroIdNaoDerrubaACarga(factory) -> None:
    # Ex.: um usuario criado depois pela TASK-USER-005 com o e-mail de um da carga.
    email = LOCAL_USERS[0][1]
    with factory.begin() as session:
        session.add(UserModel(id="id-criado-depois", email=email, status=UserStatus.ACTIVE.value))

    assert seed_local_users(LOCAL, factory) == len(LOCAL_USERS) - 1
    assert _count(factory) == len(LOCAL_USERS)


@pytest.mark.parametrize("ambiente", ["test", "development", "production"])
def test_RecusaRodarForaDoAmbienteLocal(factory, ambiente: str) -> None:
    with pytest.raises(RuntimeError, match="SURA_ENV=local"):
        seed_local_users(UsersSettings(sura_env=ambiente), factory)

    assert _count(factory) == 0


def test_DadosSaoFicticiosECobremTodasAsSituacoes() -> None:
    emails = [email for _, email, _ in LOCAL_USERS]

    assert all(email.endswith(("@exemplo.com", "@sura.local")) for email in emails)
    assert all(email == email.lower() for email in emails)
    assert {status for _, _, status in LOCAL_USERS} == set(UserStatus)
    # Coerente com o exemplo de findUserIdentityByEmail no contrato.
    assert ("user-1", "adriana.almeida@exemplo.com", UserStatus.ACTIVE) in LOCAL_USERS


def test_UsuarioDeDesenvolvimentoRecebeOAdminSemDuplicar(factory) -> None:
    seed_local_users(LOCAL, factory)
    seed_local_users(LOCAL, factory)

    with factory() as session:
        links = session.execute(select(UserRoleModel.user_id, UserRoleModel.role_code)).all()

    assert links == [("dev-user-local", "admin")]
