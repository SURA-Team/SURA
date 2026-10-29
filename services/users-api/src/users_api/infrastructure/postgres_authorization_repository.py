"""Repositorio PostgreSQL de perfis, permissoes e vinculos (TASK-USER-004, TASK-USER-011 e
TASK-USER-015)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    InvalidCatalogError,
    RoleAlreadyExistsError,
    RoleDeletionProtectedError,
    RoleInUseError,
    RoleNotFoundError,
)
from users_api.domain.authorization import (
    CatalogChange,
    CatalogPermission,
    Grant,
    PermissionDefinition,
    PermissionScope,
    Role,
)
from users_api.domain.user import PropertyManagerCandidate, UserStatus
from users_api.infrastructure.database import (
    JobTitleRoleModel,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserRoleModel,
)


def _active_role_permissions(*columns: Any) -> Select[Any]:
    """Concessoes cuja permissao nao foi descontinuada: as unicas que contam (ADR-030)."""

    return (
        select(*columns)
        .join(PermissionModel, PermissionModel.code == RolePermissionModel.permission_code)
        .where(PermissionModel.discontinued.is_(False))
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
                _active_role_permissions(
                    RolePermissionModel.permission_code, RolePermissionModel.scope
                ).where(RolePermissionModel.role_code.in_(role_codes))
            )

            return [
                Grant(code, PermissionScope(scope) if scope is not None else None)
                for code, scope in rows
            ]

    def list_roles_granting(self, permission_code: str) -> tuple[str, ...]:
        with self._session_factory() as session:
            return tuple(
                session.scalars(
                    _active_role_permissions(RolePermissionModel.role_code)
                    .where(RolePermissionModel.permission_code == permission_code)
                    .distinct()
                )
            )

    def list_active_users_with_roles(
        self, role_codes: Sequence[str]
    ) -> list[PropertyManagerCandidate]:
        with self._session_factory() as session:
            users = session.scalars(
                select(UserModel).where(
                    UserModel.status == UserStatus.ACTIVE.value,
                    UserModel.id.in_(
                        select(UserRoleModel.user_id).where(UserRoleModel.role_code.in_(role_codes))
                    ),
                )
            )

            return [
                PropertyManagerCandidate(
                    user_id=user.id,
                    # Mesma regra do `UserLink`: nulo so quando nao ha nome nenhum.
                    name=f"{user.first_name or ''} {user.last_name or ''}".strip() or None,
                    email=user.email,
                )
                for user in users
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

    def list_roles(self, offset: int, limit: int) -> tuple[tuple[Role, ...], int]:
        with self._session_factory() as session:
            total = session.scalar(select(func.count()).select_from(RoleModel)) or 0
            models = list(
                session.scalars(
                    select(RoleModel)
                    .order_by(RoleModel.name, RoleModel.code)
                    .offset(offset)
                    .limit(limit)
                )
            )
            grants = _grants_of(session, [model.code for model in models if not model.protected])

            return tuple(_role(model, grants.get(model.code, ())) for model in models), total

    def get_role(self, code: str) -> Role | None:
        with self._session_factory() as session:
            model = session.get(RoleModel, code)
            if model is None:
                return None

            return _role(model, _grants_of(session, [code]).get(code, ()))

    def list_catalog(
        self, service: str | None, include_discontinued: bool
    ) -> tuple[CatalogPermission, ...]:
        statement = select(PermissionModel).order_by(PermissionModel.code)
        if service is not None:
            statement = statement.where(PermissionModel.service == service)
        if not include_discontinued:
            statement = statement.where(PermissionModel.discontinued.is_(False))

        with self._session_factory() as session:
            return tuple(
                CatalogPermission(
                    code=model.code,
                    service=model.service,
                    description=model.description,
                    allowed_scopes=tuple(PermissionScope(scope) for scope in model.allowed_scopes),
                    discontinued=model.discontinued,
                )
                for model in session.scalars(statement)
            )

    def replace_role_permissions(
        self,
        code: str,
        grants: Sequence[Grant],
        before_commit: Callable[[tuple[str, ...]], None],
    ) -> tuple[Role, tuple[str, ...]] | None:
        with self._session_factory.begin() as session:
            # Serializa substituicoes simultaneas do mesmo perfil: em READ COMMITTED, o
            # DELETE da segunda nao veria as linhas da primeira. So no PostgreSQL.
            if session.get_bind().dialect.name == "postgresql":
                session.execute(
                    select(func.pg_advisory_xact_lock(func.hashtext(f"role-permissions:{code}")))
                )
            model = session.get(RoleModel, code)
            if model is None:
                return None

            session.execute(
                delete(RolePermissionModel).where(RolePermissionModel.role_code == code)
            )
            session.add_all(
                RolePermissionModel(
                    role_code=code,
                    permission_code=grant.code,
                    scope=grant.scope.value if grant.scope is not None else None,
                )
                for grant in grants
            )
            session.flush()

            # Os perfis do cargo sao copiados para `user_roles` no convite (ADR-030): os
            # usuarios com o perfil, pelo cargo ou por atribuicao direta, estao todos ali.
            user_ids = tuple(
                session.scalars(
                    select(UserRoleModel.user_id)
                    .where(UserRoleModel.role_code == code)
                    .order_by(UserRoleModel.user_id)
                )
            )
            role = _role(model, _grants_of(session, [code]).get(code, ()))
            before_commit(user_ids)

            return role, user_ids

    def create_role(self, code: str, name: str, description: str | None) -> Role:
        """Cadastra um perfil sem permissoes. Codigo repetido lanca RoleAlreadyExistsError."""

        try:
            with self._session_factory.begin() as session:
                if session.get(RoleModel, code) is not None:
                    raise RoleAlreadyExistsError
                session.add(
                    RoleModel(code=code, name=name, description=description, protected=False)
                )
        except IntegrityError as exc:
            # Outro cadastro gravou o mesmo codigo entre a conferencia e a confirmacao.
            raise RoleAlreadyExistsError from exc

        return Role(code=code, name=name, protected=False, permissions=(), description=description)

    def update_role(self, code: str, name: str, description: str | None) -> Role:
        """Substitui nome e descricao, inclusive do `admin`. O codigo nao muda."""

        with self._session_factory.begin() as session:
            model = session.get(RoleModel, code)
            if model is None:
                raise RoleNotFoundError
            model.name = name
            model.description = description
            session.flush()

            return _role(model, _grants_of(session, [code]).get(code, ()))

    def delete_role(self, code: str) -> None:
        """Exclui um perfil sem uso. Lanca RoleNotFoundError, RoleDeletionProtectedError
        (o `admin`) e RoleInUseError com as contagens de cargos e usuarios."""

        with self._session_factory.begin() as session:
            model = session.get(RoleModel, code)
            if model is None:
                raise RoleNotFoundError
            if model.protected:
                raise RoleDeletionProtectedError

            job_titles_count = (
                session.scalar(
                    select(func.count())
                    .select_from(JobTitleRoleModel)
                    .where(JobTitleRoleModel.role_code == code)
                )
                or 0
            )
            users_count = (
                session.scalar(
                    select(func.count())
                    .select_from(UserRoleModel)
                    .where(UserRoleModel.role_code == code)
                )
                or 0
            )
            if job_titles_count or users_count:
                raise RoleInUseError(job_titles_count, users_count)

            # As permissoes do proprio perfil saem com ele; nao sao "uso" (so cargo e usuario).
            session.execute(
                delete(RolePermissionModel).where(RolePermissionModel.role_code == code)
            )
            session.delete(model)


def _grants_of(session: Session, role_codes: Sequence[str]) -> dict[str, tuple[Grant, ...]]:
    """Permissoes nao descontinuadas de cada perfil, ordenadas por `code` e escopo."""

    if not role_codes:
        return {}

    rows = session.execute(
        _active_role_permissions(
            RolePermissionModel.role_code,
            RolePermissionModel.permission_code,
            RolePermissionModel.scope,
        ).where(RolePermissionModel.role_code.in_(role_codes))
    )
    grants: dict[str, list[Grant]] = {}
    for role_code, permission_code, scope in rows:
        grants.setdefault(role_code, []).append(
            Grant(permission_code, PermissionScope(scope) if scope is not None else None)
        )

    # A concessao sem escopo vem antes das condicionais do mesmo codigo.
    def order(grant: Grant) -> tuple[str, str]:
        return grant.code, "" if grant.scope is None else grant.scope.value

    return {role_code: tuple(sorted(items, key=order)) for role_code, items in grants.items()}


def _role(model: RoleModel, grants: tuple[Grant, ...]) -> Role:
    """O `admin` sai com `permissions` vazio: tem todas, sem escopo (ADR-030)."""

    return Role(
        code=model.code,
        name=model.name,
        protected=model.protected,
        permissions=() if model.protected else grants,
        description=model.description,
    )
