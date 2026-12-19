"""Repositorio PostgreSQL do diretorio de colaboradores do Chat (SPEC-022 e SPEC-023).

So leitura e so as colunas do `UserDirectoryEntry`: nunca e-mail, telefone, CPF ou
endereco. Os identificadores de propriedade, setor e cargo sao os guardados no vinculo oficial,
sem consultar o banco de Estrutura Organizacional (ADR-001).

As permissoes `chat.*` de cada colaborador (`chatPermissions`, SPEC-023, ADR-045) sao
calculadas na hora, numa consulta por chamada, sem cache, com a regra de
`getUserAuthorization`: concessoes sem escopo dos perfis do usuario, sem as descontinuadas,
e todas as ativas para o `admin` (ADR-030).
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import ColumnElement, Row, select, true, union
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.user import CHAT_PERMISSION_PREFIX, UserDirectoryEntry, UserStatus
from users_api.infrastructure.database import (
    PermissionModel,
    RolePermissionModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
)


class PostgresChatDirectory:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_active(self, property_id: str | None = None) -> tuple[UserDirectoryEntry, ...]:
        condition = UserModel.status == UserStatus.ACTIVE.value
        if property_id is not None:
            # So o ativo tem vinculo vigente: o do inativo ja foi encerrado (RN-USER-82).
            condition = condition & (UserOfficialLinkModel.property_id == property_id)

        return self._select(condition)

    def find_by_ids(self, user_ids: Sequence[str]) -> tuple[UserDirectoryEntry, ...]:
        if not user_ids:
            return ()

        return self._select(UserModel.id.in_(list(user_ids)))

    def _select(self, condition: ColumnElement[bool]) -> tuple[UserDirectoryEntry, ...]:
        statement = (
            select(
                UserModel.id,
                UserModel.first_name,
                UserModel.last_name,
                UserModel.status,
                UserModel.photo_file_id,
                UserOfficialLinkModel.property_id,
                UserOfficialLinkModel.sector_id,
                UserOfficialLinkModel.job_title_id,
            )
            .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
            .where(condition)
        )
        with self._session_factory() as session:
            rows = session.execute(statement).all()
            permissions = _chat_permissions(session, condition) if rows else {}

        return tuple(_entry(row, permissions.get(row.id, ())) for row in rows)


def _chat_permissions(
    session: Session, condition: ColumnElement[bool]
) -> dict[str, tuple[str, ...]]:
    """Codigos `chat.*` sem escopo de cada usuario que atende a `condition`.

    Uma consulta: a uniao das concessoes dos perfis com, para quem tem o `admin`, todas as
    permissoes `chat.*` ativas. A concessao so com escopo nao entra (fail closed).
    """

    # O mesmo vinculo de `_select`: a condicao por propriedade (SPEC-035) usa a tabela dele.
    users = (
        select(UserModel.id)
        .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
        .where(condition)
    )
    is_chat = PermissionModel.code.startswith(CHAT_PERMISSION_PREFIX, autoescape=True)
    active = PermissionModel.discontinued.is_(False)

    granted = (
        select(UserRoleModel.user_id, PermissionModel.code)
        .join(RolePermissionModel, RolePermissionModel.role_code == UserRoleModel.role_code)
        .join(PermissionModel, PermissionModel.code == RolePermissionModel.permission_code)
        .where(
            UserRoleModel.user_id.in_(users),
            RolePermissionModel.scope.is_(None),
            active,
            is_chat,
        )
    )
    admin = (
        select(UserRoleModel.user_id, PermissionModel.code)
        .join(PermissionModel, true())
        .where(
            UserRoleModel.user_id.in_(users),
            UserRoleModel.role_code == ADMIN_ROLE_CODE,
            active,
            is_chat,
        )
    )

    codes: dict[str, set[str]] = {}
    for user_id, code in session.execute(union(granted, admin)):
        codes.setdefault(user_id, set()).add(code)

    return {user_id: tuple(sorted(items)) for user_id, items in codes.items()}


def _entry(row: Row, chat_permissions: tuple[str, ...]) -> UserDirectoryEntry:
    status = UserStatus(row.status)
    # A inativacao encerra o vinculo (RN-USER-82), embora os ids continuem guardados.
    has_link = row.property_id is not None and status is not UserStatus.INACTIVE

    return UserDirectoryEntry(
        user_id=row.id,
        # Nome completo so com nome e sobrenome, como em `User.name`.
        name=f"{row.first_name} {row.last_name}" if row.first_name and row.last_name else None,
        status=status,
        photo_file_id=row.photo_file_id,
        property_id=row.property_id if has_link else None,
        job_title_id=row.job_title_id if has_link else None,
        sector_id=row.sector_id if has_link else None,
        chat_permissions=chat_permissions,
    )
