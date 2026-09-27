"""A atualizacao de custo ocorre somente depois de login valido."""

import bcrypt

from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User
from auth_api.infrastructure.repositories.in_memory_user_repository import (
    InMemoryUserRepository,
)
from auth_api.settings import AuthSettings


class CountingUserRepository(InMemoryUserRepository):
    saves = 0

    def save(self, user: User) -> None:
        self.saves += 1
        super().save(user)


def _build_service(password_hash: str) -> tuple[AuthService, CountingUserRepository]:
    settings = AuthSettings()
    repository = CountingUserRepository(
        [
            User(
                user_id="user-001",
                email="user@example.com",
                password_hash=password_hash,
            )
        ]
    )
    repository.saves = 0
    service = AuthService(
        repository,
        PasswordService(),
        JwtTokenService(settings=settings),
        settings=settings,
    )
    return service, repository


def test_login_valido_atualiza_hash_de_custo_10_sem_exigir_composicao() -> None:
    password = "senha-legada"
    old_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=10)
    ).decode()
    service, repository = _build_service(old_hash)

    response = service.login("user@example.com", password)

    assert response["success"] is True
    assert repository.saves == 1
    updated_user = repository.get_by_email("user@example.com")
    assert updated_user is not None
    assert updated_user.password_hash.startswith("$2b$12$")


def test_login_valido_nao_regrava_hash_de_custo_12() -> None:
    password = "Senha@123"
    password_hash = PasswordService().hash_password(password)
    service, repository = _build_service(password_hash)

    response = service.login("user@example.com", password)

    assert response["success"] is True
    assert repository.saves == 0
    assert repository.get_by_email("user@example.com").password_hash == password_hash


def test_login_invalido_nao_regrava_hash_antigo() -> None:
    password_hash = bcrypt.hashpw(b"Senha@123", bcrypt.gensalt(rounds=10)).decode()
    service, repository = _build_service(password_hash)

    response = service.login("user@example.com", "Outra@123")

    assert response["success"] is False
    assert repository.saves == 0
