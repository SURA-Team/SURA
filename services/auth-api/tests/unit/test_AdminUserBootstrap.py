from __future__ import annotations

import pytest
from sqlalchemy import select

from auth_api.application.admin_user_bootstrap import (
    ensure_admin_user,
    validate_admin_user_settings,
)
from auth_api.application.password_service import PasswordService
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.database.models import UserModel
from auth_api.infrastructure.repositories import PostgresUserRepository
from auth_api.settings import AuthSettings


def test_EnsureAdminUserCriaAdminQuandoNaoExiste() -> None:
    password_service = PasswordService()
    repository = _create_postgres_user_repository()
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        auth_dev_user_id="bootstrap-admin",
        auth_dev_user_email="Admin@Sura.Local",
        auth_dev_user_password="Admin@123456",
        auth_dev_user_roles=("operador",),
        auth_dev_user_status="ACTIVE",
    )

    result = ensure_admin_user(settings, repository, password_service)
    persisted_user = repository.get_by_email("admin@sura.local")

    assert result.created is True
    assert persisted_user is not None
    assert persisted_user.user_id == "bootstrap-admin"
    assert persisted_user.password_hash != "Admin@123456"
    assert password_service.verify_password("Admin@123456", persisted_user.password_hash) is True
    assert persisted_user.roles == ("admin", "operador")
    assert persisted_user.status == UserStatus.ACTIVE


def test_EnsureAdminUserNaoDuplicaQuandoEmailJaExiste() -> None:
    repository = _create_postgres_user_repository()
    password_service = PasswordService()
    repository.save(
        User(
            user_id="existing-admin",
            email="admin@sura.local",
            password_hash=password_service.hash_password("SenhaExistente@123"),
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        auth_dev_user_id="new-admin",
        auth_dev_user_email="admin@sura.local",
        auth_dev_user_password="Admin@123456",
        auth_dev_user_roles=("admin",),
    )

    result = ensure_admin_user(settings, repository, password_service)

    assert result.created is False
    assert result.user.user_id == "existing-admin"

    with repository._session_factory() as session:
        persisted_ids = session.scalars(select(UserModel.id)).all()

    assert persisted_ids == ["existing-admin"]


def test_ValidateAdminUserSettingsRejeitaVariavelObrigatoriaAusente() -> None:
    with pytest.raises(ValueError, match="AUTH_DEV_USER_EMAIL"):
        validate_admin_user_settings(
            AuthSettings(
                database_url="sqlite+pysqlite:///:memory:",
                auth_dev_user_password="Admin@123456",
            )
        )


def test_EnsureAdminUserUsaPasswordServiceParaGerarHash() -> None:
    password_service = _SpyPasswordService()
    repository = _create_postgres_user_repository()
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        auth_dev_user_email="admin@sura.local",
        auth_dev_user_password="Admin@123456",
        auth_dev_user_roles=(),
    )

    result = ensure_admin_user(settings, repository, password_service)

    assert result.created is True
    assert password_service.hash_calls == ["Admin@123456"]
    assert repository.get_by_email("admin@sura.local").password_hash == "hashed::Admin@123456"


def _create_postgres_user_repository() -> PostgresUserRepository:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    return PostgresUserRepository(create_session_factory(engine))


class _SpyPasswordService:
    def __init__(self) -> None:
        self.hash_calls: list[str] = []

    def hash_password(self, plain_password: str) -> str:
        self.hash_calls.append(plain_password)
        return f"hashed::{plain_password}"
