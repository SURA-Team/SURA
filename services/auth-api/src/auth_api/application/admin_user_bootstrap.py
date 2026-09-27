"""Helpers para bootstrap operacional de usuario administrador."""

from __future__ import annotations

from dataclasses import dataclass

from auth_api.application.auth_service import UserRepository
from auth_api.application.password_service import PasswordService, validate_new_password
from auth_api.domain.user import User, UserStatus
from auth_api.settings import DEFAULT_AUTH_DEV_USER_ID, AuthSettings

ADMIN_ROLE = "admin"


@dataclass(frozen=True, slots=True)
class AdminUserBootstrapResult:
    """Resultado idempotente do bootstrap do usuario administrador."""

    created: bool
    user: User


def ensure_admin_user(
    settings: AuthSettings,
    user_repository: UserRepository,
    password_service: PasswordService,
) -> AdminUserBootstrapResult:
    """Cria o admin se ele ainda nao existir para o e-mail configurado."""

    validate_admin_user_settings(settings)

    existing_user = user_repository.get_by_email(settings.auth_dev_user_email)

    if existing_user is not None:
        return AdminUserBootstrapResult(created=False, user=existing_user)

    admin_user = build_configured_user(
        settings,
        password_service,
        ensure_admin_role=True,
    )
    user_repository.save(admin_user)
    return AdminUserBootstrapResult(created=True, user=admin_user)


def build_configured_user(
    settings: AuthSettings,
    password_service: PasswordService,
    *,
    ensure_admin_role: bool = False,
) -> User:
    """Materializa um usuario a partir das configuracoes compartilhadas."""

    normalized_email = settings.auth_dev_user_email.strip().lower()
    normalized_user_id = settings.auth_dev_user_id.strip() or DEFAULT_AUTH_DEV_USER_ID

    validate_new_password(settings.auth_dev_user_password)

    return User(
        user_id=normalized_user_id,
        email=normalized_email,
        password_hash=password_service.hash_password(settings.auth_dev_user_password),
        status=map_configured_user_status(settings.auth_dev_user_status),
        roles=normalize_configured_roles(
            settings.auth_dev_user_roles,
            ensure_admin_role=ensure_admin_role,
        ),
    )


def validate_admin_user_settings(settings: AuthSettings) -> None:
    """Valida configuracoes minimas para bootstrap direto no banco."""

    if not settings.database_url.strip():
        raise ValueError("DATABASE_URL deve ser informado para criar o usuario admin.")

    if not settings.auth_dev_user_email.strip():
        raise ValueError("AUTH_DEV_USER_EMAIL deve ser informado para criar o usuario admin.")

    if not settings.auth_dev_user_password.strip():
        raise ValueError("AUTH_DEV_USER_PASSWORD deve ser informado para criar o usuario admin.")

    map_configured_user_status(settings.auth_dev_user_status)


def map_configured_user_status(status: str) -> UserStatus:
    """Mapeia o status textual configurado para o enum de dominio."""

    normalized_status = status.strip().upper()

    try:
        return {
            "ACTIVE": UserStatus.ACTIVE,
            "INACTIVE": UserStatus.INACTIVE,
            "BLOCKED": UserStatus.BLOCKED,
        }[normalized_status]
    except KeyError as exc:
        raise ValueError(
            "AUTH_DEV_USER_STATUS deve ser ACTIVE, INACTIVE ou BLOCKED."
        ) from exc


def normalize_configured_roles(
    roles: tuple[str, ...],
    *,
    ensure_admin_role: bool = False,
) -> tuple[str, ...]:
    """Normaliza roles removendo vazios e duplicados, preservando ordem."""

    normalized_roles: list[str] = []

    for role in roles:
        normalized_role = role.strip()

        if not normalized_role or normalized_role in normalized_roles:
            continue

        normalized_roles.append(normalized_role)

    if ensure_admin_role and ADMIN_ROLE not in normalized_roles:
        normalized_roles.insert(0, ADMIN_ROLE)

    return tuple(normalized_roles)
