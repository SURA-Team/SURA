from __future__ import annotations

from sqlalchemy.pool import StaticPool

from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import PostgresUserRepository


def test_GetByEmailRetornaUsuarioPersistidoNormalizandoEmail() -> None:
    repository = _build_repository()
    repository.save(
        User(
            user_id="user-001",
            email="Admin@Sura.Local",
            password_hash="hash-seguro",
            status=UserStatus.ACTIVE,
            roles=("admin", "operador"),
        )
    )

    user = repository.get_by_email(" ADMIN@SURA.LOCAL ")

    assert user is not None
    assert user.user_id == "user-001"
    assert user.email == "admin@sura.local"
    assert user.password_hash == "hash-seguro"
    assert user.status == UserStatus.ACTIVE
    assert user.roles == ("admin", "operador")


def test_GetByEmailRetornaNoneQuandoUsuarioNaoExiste() -> None:
    repository = _build_repository()

    assert repository.get_by_email("nao-existe@sura.local") is None


def test_SaveAtualizaUsuarioExistenteSemExporPasswordHashNoModelo() -> None:
    repository = _build_repository()
    repository.save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash="hash-1",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    repository.save(
        User(
            user_id="user-001",
            email="novo@sura.local",
            password_hash="hash-2",
            status=UserStatus.BLOCKED,
            roles=(),
        )
    )

    old_email_user = repository.get_by_email("admin@sura.local")
    updated_user = repository.get_by_email("novo@sura.local")

    assert old_email_user is None
    assert updated_user is not None
    assert updated_user.password_hash == "hash-2"
    assert updated_user.status == UserStatus.BLOCKED
    assert updated_user.roles == ()


def test_GetByIdRetornaUsuarioPersistido() -> None:
    repository = _build_repository()
    repository.save(
        User(
            user_id="user-999",
            email="bob@example.com",
            password_hash="hash-seguro",
            status=UserStatus.ACTIVE,
            roles=("operador",),
        )
    )

    user = repository.get_by_id("user-999")

    assert user is not None
    assert user.user_id == "user-999"
    assert user.email == "bob@example.com"
    assert user.password_hash == "hash-seguro"
    assert user.status == UserStatus.ACTIVE
    assert user.roles == ("operador",)


def test_GetByIdRetornaNoneParaIdInexistente() -> None:
    repository = _build_repository()

    assert repository.get_by_id("id-inexistente") is None


def test_GetByIdRefleteSaveAtualizado() -> None:
    repository = _build_repository()
    repository.save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash="hash-1",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    repository.save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash="hash-2",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )

    user = repository.get_by_id("user-001")

    assert user is not None
    assert user.password_hash == "hash-2"


def _build_repository() -> PostgresUserRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresUserRepository(create_session_factory(engine))
