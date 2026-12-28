"""Helpers para bootstrap operacional de usuario administrador.

A Auth API grava somente a credencial do identificador configurado. O usuario precisa
existir no Servico de Usuarios, que guarda o e-mail e a situacao (ADR-025, TASK-AUTH-030).
"""

from __future__ import annotations

from dataclasses import dataclass

from auth_api.application.password_service import PasswordService, validate_new_password
from auth_api.application.ports.credential_repository import CredentialRepository
from auth_api.domain.user import UserCredential
from auth_api.settings import DEFAULT_AUTH_DEV_USER_ID, AuthSettings

ADMIN_ROLE = "admin"


@dataclass(frozen=True, slots=True)
class AdminUserBootstrapResult:
    """Resultado idempotente do bootstrap do usuario administrador."""

    created: bool
    credential: UserCredential


def ensure_admin_user(
    settings: AuthSettings,
    credential_repository: CredentialRepository,
    password_service: PasswordService,
) -> AdminUserBootstrapResult:
    """Cria a credencial do admin se ela ainda nao existir para o identificador configurado."""

    validate_admin_user_settings(settings)

    admin_credential = build_configured_credential(
        settings,
        password_service,
        ensure_admin_role=True,
    )
    existing_credential = credential_repository.get_by_id(admin_credential.user_id)

    if existing_credential is not None:
        return AdminUserBootstrapResult(created=False, credential=existing_credential)

    credential_repository.save(admin_credential)
    return AdminUserBootstrapResult(created=True, credential=admin_credential)


def build_configured_credential(
    settings: AuthSettings,
    password_service: PasswordService,
    *,
    ensure_admin_role: bool = False,
) -> UserCredential:
    """Materializa a credencial a partir das configuracoes compartilhadas."""

    normalized_user_id = settings.auth_dev_user_id.strip() or DEFAULT_AUTH_DEV_USER_ID

    # A senha configurada e uma senha nova e passa pela politica (TASK-AUTH-017).
    validate_new_password(settings.auth_dev_user_password)

    return UserCredential(
        user_id=normalized_user_id,
        password_hash=password_service.hash_password(settings.auth_dev_user_password),
        roles=normalize_configured_roles(
            settings.auth_dev_user_roles,
            ensure_admin_role=ensure_admin_role,
        ),
    )


def validate_admin_user_settings(settings: AuthSettings) -> None:
    """Valida configuracoes minimas para bootstrap direto no banco."""

    if not settings.database_url.strip():
        raise ValueError("DATABASE_URL deve ser informado para criar o usuario admin.")

    if not settings.auth_dev_user_password.strip():
        raise ValueError("AUTH_DEV_USER_PASSWORD deve ser informado para criar o usuario admin.")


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
