from __future__ import annotations

import pytest
from sqlalchemy import select

from auth_api.application.admin_user_bootstrap import (
    ensure_admin_user,
    validate_admin_user_settings,
)
from auth_api.application.password_service import PasswordService
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.database.models import UserModel
from auth_api.infrastructure.repositories import PostgresCredentialRepository
from auth_api.settings import AuthSettings


def test_EnsureAdminUserCriaCredencialQuandoNaoExiste() -> None:
    password_service = PasswordService()
    repository = _create_credential_repository()
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        auth_dev_user_id="bootstrap-admin",
        auth_dev_user_password="Admin@123456",
        auth_dev_user_roles=("operador",),
    )

    result = ensure_admin_user(settings, repository, password_service)
    persisted = repository.get_by_id("bootstrap-admin")

    assert result.created is True
    assert persisted is not None
    assert persisted.password_hash != "Admin@123456"
    assert password_service.verify_password("Admin@123456", persisted.password_hash) is True
    assert persisted.roles == ("admin", "operador")


def test_EnsureAdminUserNaoDuplicaQuandoCredencialJaExiste() -> None:
    repository = _create_credential_repository()
    password_service = PasswordService()
    repository.save(
        UserCredential(
            user_id="existing-admin",
            password_hash=password_service.hash_password("SenhaExistente@123"),
            roles=("admin",),
        )
    )
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        auth_dev_user_id="existing-admin",
        auth_dev_user_password="Admin@123456",
        auth_dev_user_roles=("admin",),
    )

    result = ensure_admin_user(settings, repository, password_service)

    assert result.created is False
    assert password_service.verify_password("SenhaExistente@123", result.credential.password_hash)

    with repository._session_factory() as session:
        persisted_ids = session.scalars(select(UserModel.id)).all()

    assert persisted_ids == ["existing-admin"]


def test_ValidateAdminUserSettingsRejeitaVariavelObrigatoriaAusente() -> None:
    with pytest.raises(ValueError, match="AUTH_DEV_USER_PASSWORD"):
        validate_admin_user_settings(AuthSettings(database_url="sqlite+pysqlite:///:memory:"))


def test_EnsureAdminUserUsaPasswordServiceParaGerarHash() -> None:
    password_service = _SpyPasswordService()
    repository = _create_credential_repository()
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        auth_dev_user_password="Admin@123456",
        auth_dev_user_roles=(),
    )

    result = ensure_admin_user(settings, repository, password_service)

    assert result.created is True
    assert password_service.hash_calls == ["Admin@123456"]
    # Sem AUTH_DEV_USER_ID, vale o identificador dos exemplos do contrato de Usuarios.
    assert repository.get_by_id("user-1").password_hash == "hashed::Admin@123456"


def _create_credential_repository() -> PostgresCredentialRepository:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    return PostgresCredentialRepository(create_session_factory(engine))


class _SpyPasswordService:
    def __init__(self) -> None:
        self.hash_calls: list[str] = []

    def hash_password(self, plain_password: str) -> str:
        self.hash_calls.append(plain_password)
        return f"hashed::{plain_password}"
