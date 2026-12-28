"""A atualizacao de custo ocorre somente depois de login valido (TASK-AUTH-017)."""

import logging
from datetime import UTC, datetime

import bcrypt

from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import UserAuthorization
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.temporary_password import TemporaryPassword
from auth_api.domain.user import User
from auth_api.infrastructure.repositories.in_memory_user_repository import (
    InMemoryUserRepository,
)
from auth_api.settings import AuthSettings

AGORA = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)


class CountingUserRepository(InMemoryUserRepository):
    saves = 0

    def save(self, user: User) -> None:
        self.saves += 1
        super().save(user)


class FailingSaveUserRepository(CountingUserRepository):
    """Aceita a carga inicial do construtor e falha nas gravacoes do login."""

    failing = False

    def save(self, user: User) -> None:
        if not self.failing:
            super().save(user)
            return

        self.saves += 1
        raise RuntimeError(f"banco indisponivel ao gravar {user.password_hash}")


class FixedRolesResolver:
    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization:
        return UserAuthorization(user_id=user_id, roles=("gestor",), permissions=())


class SingleTemporaryPasswordRepository:
    def __init__(self, temporary_password: TemporaryPassword) -> None:
        self._temporary_password = temporary_password

    def find_active(self, user_id: str) -> TemporaryPassword | None:
        if user_id != self._temporary_password.user_id:
            return None

        return self._temporary_password


def _hash_custo_10(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode()


def _build_service(
    password_hash: str,
    repository_class: type[CountingUserRepository] = CountingUserRepository,
    **service_kwargs,
) -> tuple[AuthService, CountingUserRepository]:
    settings = AuthSettings()
    repository = repository_class(
        [
            User(
                user_id="user-001",
                email="user@example.com",
                password_hash=password_hash,
                roles=("operador",),
            )
        ]
    )
    repository.saves = 0
    service = AuthService(
        repository,
        PasswordService(),
        JwtTokenService(settings=settings),
        settings=settings,
        clock=lambda: AGORA,
        **service_kwargs,
    )
    return service, repository


def test_login_valido_atualiza_hash_de_custo_10_sem_exigir_composicao() -> None:
    password = "senha-legada"
    service, repository = _build_service(_hash_custo_10(password))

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
    service, repository = _build_service(_hash_custo_10("Senha@123"))

    response = service.login("user@example.com", "Outra@123")

    assert response["success"] is False
    assert repository.saves == 0


def test_falha_ao_regravar_hash_nao_impede_o_login(caplog) -> None:
    # A regravacao e transparente ao usuario: o banco falhar nao vira erro 500.
    password = "senha-legada"
    old_hash = _hash_custo_10(password)
    service, repository = _build_service(old_hash, FailingSaveUserRepository)
    repository.failing = True
    caplog.set_level(logging.DEBUG)

    response = service.login("user@example.com", password)

    assert response["success"] is True
    assert repository.saves == 1
    assert repository.get_by_email("user@example.com").password_hash == old_hash
    assert "Falha ao regravar o hash da senha" in caplog.text
    assert password not in caplog.text
    assert "$2b$12$" not in caplog.text


def test_login_com_senha_temporaria_nao_regrava_o_hash_da_senha_definitiva() -> None:
    # ADR-026: a senha temporaria do convite nunca substitui a senha definitiva.
    definitive_hash = _hash_custo_10("Definitiva#2026")
    temporary_password = TemporaryPassword.issue(
        temporary_password_id="temp-001",
        user_id="user-001",
        password_hash=PasswordService().hash_password("Temporaria#2026"),
        idempotency_key="convite-001",
        issued_at=AGORA,
    )
    service, repository = _build_service(
        definitive_hash,
        temporary_password_repository=SingleTemporaryPasswordRepository(temporary_password),
    )

    service.login("user@example.com", "Temporaria#2026")

    assert repository.saves == 0
    assert repository.get_by_email("user@example.com").password_hash == definitive_hash


def test_regravacao_preserva_os_perfis_guardados_na_credencial() -> None:
    # Os perfis resolvidos para o token nao substituem os guardados (TASK-AUTH-018).
    password = "senha-legada"
    service, repository = _build_service(
        _hash_custo_10(password),
        roles_resolver=FixedRolesResolver(),
    )

    response = service.login("user@example.com", password)

    assert response["success"] is True
    assert response["data"]["user"]["roles"] == ["gestor"]
    stored_user = repository.get_by_email("user@example.com")
    assert stored_user.password_hash.startswith("$2b$12$")
    assert stored_user.roles == ("operador",)
