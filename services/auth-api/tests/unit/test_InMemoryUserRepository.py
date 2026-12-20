from __future__ import annotations

from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import InMemoryUserRepository


def test_GetByEmailRetornaUsuarioNormalizandoEmail() -> None:
    user = User(
        user_id="user-001",
        email="Admin@Sura.Local",
        password_hash="hashed-password",
        status=UserStatus.ACTIVE,
        roles=("admin",),
    )
    repository = InMemoryUserRepository([user])

    found = repository.get_by_email(" admin@sura.local ")

    assert found == user


def test_GetByEmailRetornaNoneQuandoUsuarioNaoExiste() -> None:
    repository = InMemoryUserRepository()

    assert repository.get_by_email("nao-existe@sura.local") is None


def test_SaveSubstituiUsuarioDoMesmoEmailNormalizado() -> None:
    repository = InMemoryUserRepository()
    first_user = User(
        user_id="user-001",
        email="admin@sura.local",
        password_hash="hash-1",
    )
    second_user = User(
        user_id="user-002",
        email="Admin@Sura.Local",
        password_hash="hash-2",
    )

    repository.save(first_user)
    repository.save(second_user)

    assert repository.get_by_email("admin@sura.local") == second_user


def test_SaveComMesmoEmailNormalizadoENovoUserIdRemoveIdAntigoDoIndicePorId() -> None:
    repository = InMemoryUserRepository()
    first_user = User(
        user_id="user-001",
        email="admin@sura.local",
        password_hash="hash-1",
    )
    second_user = User(
        user_id="user-002",
        email="Admin@Sura.Local",
        password_hash="hash-2",
    )

    repository.save(first_user)
    repository.save(second_user)

    assert repository.get_by_id("user-001") is None
    assert repository.get_by_id("user-002") == second_user
    assert repository.get_by_email("admin@sura.local") == second_user


def test_GetByIdRetornaUsuarioPorId() -> None:
    user = User(
        user_id="user-001",
        email="alice@example.com",
        password_hash="hashed-password",
        status=UserStatus.ACTIVE,
        roles=("admin",),
    )
    repository = InMemoryUserRepository([user])

    found = repository.get_by_id("user-001")

    assert found == user


def test_GetByIdRetornaNoneParaIdInexistente() -> None:
    repository = InMemoryUserRepository()

    assert repository.get_by_id("id-inexistente") is None


def test_GetByIdRefleteSaveAtualizado() -> None:
    repository = InMemoryUserRepository()
    user = User(
        user_id="user-001",
        email="alice@example.com",
        password_hash="hash-1",
    )
    updated = User(
        user_id="user-001",
        email="alice@example.com",
        password_hash="hash-2",
    )

    repository.save(user)
    repository.save(updated)

    found = repository.get_by_id("user-001")

    assert found is not None
    assert found.password_hash == "hash-2"


def test_ClearRemoveUsuarios() -> None:
    repository = InMemoryUserRepository(
        [
            User(
                user_id="user-001",
                email="admin@sura.local",
                password_hash="hashed-password",
            )
        ]
    )

    repository.clear()

    assert repository.get_by_email("admin@sura.local") is None
