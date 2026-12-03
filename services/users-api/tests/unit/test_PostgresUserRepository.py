from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from users_api.domain.user import UserIdentity, UserStatus
from users_api.infrastructure.database import (
    Base,
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository


@pytest.fixture
def factory():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)

    with session_factory.begin() as session:
        session.add(UserModel(id="user-1", email="adriana.almeida@exemplo.com", status="active"))

    return session_factory


def test_ConsultaPorEmailEPorIdentificador(factory) -> None:
    repository = PostgresUserRepository(factory)
    expected = UserIdentity("user-1", "adriana.almeida@exemplo.com", UserStatus.ACTIVE)

    assert repository.find_by_email("adriana.almeida@exemplo.com") == expected
    assert repository.get_by_id("user-1") == expected


def test_UsuarioInexistenteDevolveNone(factory) -> None:
    repository = PostgresUserRepository(factory)

    assert repository.find_by_email("ninguem@exemplo.com") is None
    assert repository.get_by_id("user-999") is None


def test_ComparacaoDoEmailEExata(factory) -> None:
    # O e-mail e gravado e consultado em minusculas (contrato de Usuarios).
    assert PostgresUserRepository(factory).find_by_email("Adriana.Almeida@exemplo.com") is None


def test_EmailEUnico(factory) -> None:
    with pytest.raises(IntegrityError), factory.begin() as session:
        session.add(UserModel(id="user-2", email="adriana.almeida@exemplo.com", status="active"))


def test_NomesPorIdentificadorEmQualquerSituacao(factory) -> None:
    # Usado por `lookupUsersByIds` e pelos responsaveis que ficam no 409 (SPEC-013, D9).
    with factory.begin() as session:
        session.add_all(
            [
                UserModel(
                    id="user-2",
                    email="bruno@exemplo.com",
                    status="inactive",
                    first_name="Bruno",
                    last_name="Carvalho",
                ),
                UserModel(id="user-3", email="so-nome@exemplo.com", status="active", first_name="Ana"),
            ]
        )

    names = PostgresUserRepository(factory).names_by_ids(["user-2", "user-1", "user-3", "user-999"])

    # user-1 ainda nao tem nome; o inexistente fica de fora.
    assert names == {"user-2": "Bruno Carvalho", "user-1": None, "user-3": "Ana"}


def test_NomesSemIdentificadorNaoConsultaOBanco(factory) -> None:
    assert PostgresUserRepository(factory).names_by_ids([]) == {}
