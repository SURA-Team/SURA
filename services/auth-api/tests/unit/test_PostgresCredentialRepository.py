from __future__ import annotations

from sqlalchemy import inspect
from sqlalchemy.pool import StaticPool

from auth_api.domain.user import UserCredential
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import PostgresCredentialRepository


def test_GetByIdRetornaCredencialPersistida() -> None:
    repository = _build_repository()
    repository.save(
        UserCredential(
            user_id="user-999",
            password_hash="hash-seguro",
            roles=("admin", "operador"),
        )
    )

    credential = repository.get_by_id("user-999")

    assert credential == UserCredential(
        user_id="user-999",
        password_hash="hash-seguro",
        roles=("admin", "operador"),
    )


def test_GetByIdRetornaNoneParaIdInexistente() -> None:
    repository = _build_repository()

    assert repository.get_by_id("id-inexistente") is None
    assert repository.get_by_id("") is None


def test_SaveAtualizaHashEPapeisDaCredencialExistente() -> None:
    repository = _build_repository()
    repository.save(UserCredential(user_id="user-001", password_hash="hash-1", roles=("admin",)))
    repository.save(UserCredential(user_id="user-001", password_hash="hash-2", roles=()))

    credential = repository.get_by_id("user-001")

    assert credential is not None
    assert credential.password_hash == "hash-2"
    assert credential.roles == ()


def test_TabelaDeUsuariosNaoGuardaEmailNemSituacao() -> None:
    engine = _build_engine()

    columns = {column["name"] for column in inspect(engine).get_columns("users")}

    assert columns == {"id", "password_hash", "roles", "created_at", "updated_at"}


def _build_engine():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def _build_repository() -> PostgresCredentialRepository:
    return PostgresCredentialRepository(create_session_factory(_build_engine()))
