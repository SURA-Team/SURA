"""Repositorio PostgreSQL de perfis, permissoes e vinculos (TASK-USER-004)."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import InvalidCatalogError
from users_api.domain.authorization import (
    CatalogChange,
    Grant,
    PermissionDefinition,
    PermissionScope,
)
from users_api.infrastructure.database import (
    PermissionModel,
    RolePermissionModel,
    UserRoleModel,
)


class PostgresAuthorizationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_user_roles(self, user_id: str) -> tuple[str, ...]:
        with self._session_factory() as session:
            return tuple(
                session.scalars(
                    select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id)
                )
            )

    def list_active_permission_codes(self) -> tuple[str, ...]:
        with self._session_factory() as session:
            return tuple(
                session.scalars(
                    select(PermissionModel.code).where(PermissionModel.discontinued.is_(False))
                )
            )

    def list_role_grants(self, role_codes: Sequence[str]) -> list[Grant]:
        with self._session_factory() as session:
            rows = session.execute(
                select(RolePermissionModel.permission_code, RolePermissionModel.scope)
                .join(PermissionModel, PermissionModel.code == RolePermissionModel.permission_code)
                .where(
                    RolePermissionModel.role_code.in_(role_codes),
                    PermissionModel.discontinued.is_(False),
                )
            )

            return [
                Grant(code, PermissionScope(scope) if scope is not None else None)
                for code, scope in rows
            ]

    def replace_catalog(
        self,
        service: str,
        permissions: Sequence[PermissionDefinition],
        before_commit: Callable[[CatalogChange], None],
    ) -> CatalogChange:
        with self._session_factory.begin() as session:
            # Serializa registros simultaneos do mesmo servico; so no PostgreSQL.
            if session.get_bind().dialect.name == "postgresql":
                session.execute(
                    select(func.pg_advisory_xact_lock(func.hashtext(f"permission-catalog:{service}")))
                )
            existing = {
                model.code: model
                for model in session.scalars(
                    select(PermissionModel).where(PermissionModel.service == service)
                )
            }

            # Um codigo descontinuado nao volta ao catalogo (ADR-030).
            if any(
                permission.code in existing and existing[permission.code].discontinued
                for permission in permissions
            ):
                raise InvalidCatalogError("code")

            included: list[str] = []
            for permission in permissions:
                allowed_scopes = [scope.value for scope in permission.allowed_scopes]
                model = existing.get(permission.code)
                if model is None:
                    session.add(
                        PermissionModel(
                            code=permission.code,
                            service=service,
                            description=permission.description,
                            allowed_scopes=allowed_scopes,
                            discontinued=False,
                        )
                    )
                    included.append(permission.code)
                else:
                    model.description = permission.description
                    model.allowed_scopes = allowed_scopes

            incoming = {permission.code for permission in permissions}
            discontinued = sorted(
                code
                for code, model in existing.items()
                if not model.discontinued and code not in incoming
            )
            if discontinued:
                session.execute(
                    update(PermissionModel)
                    .where(PermissionModel.code.in_(discontinued))
                    .values(discontinued=True)
                )
                session.execute(
                    delete(RolePermissionModel).where(
                        RolePermissionModel.permission_code.in_(discontinued)
                    )
                )

            change = CatalogChange(
                service=service,
                registered=len(incoming),
                included=tuple(sorted(included)),
                discontinued=tuple(discontinued),
            )
            before_commit(change)

            return change
