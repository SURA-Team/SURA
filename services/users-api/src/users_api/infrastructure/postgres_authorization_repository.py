"""Repositorio PostgreSQL de perfis, permissoes e vinculos (TASK-USER-004, TASK-USER-011 e
TASK-USER-015)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    AdminMinimumError,
    InvalidCatalogError,
    InvalidFieldError,
    PermissionDeniedError,
    RoleAlreadyExistsError,
    RoleDeletionProtectedError,
    RoleInUseError,
    RoleNotFoundError,
    UserInvalidStateError,
    UserNotFoundError,
    UserWithoutRolesError,
)
from users_api.application.ports.authorization_repository import ReplaceUserRolesResult
from users_api.domain.authorization import (
    ADMIN_ROLE_CODE,
    ActivePermission,
    CatalogChange,
    CatalogPermission,
    Grant,
    PermissionDefinition,
    PermissionScope,
    Role,
)
from users_api.domain.inactivation import ADMIN_MINIMUM
from users_api.domain.job_title_roles import RoleRef
from users_api.domain.permissions import ADMIN_ROLE_ASSIGN
from users_api.domain.user import PropertyManagerCandidate, UserStatus
from users_api.infrastructure.database import (
    JobTitleRoleModel,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserOfficialLinkModel,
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

    def list_active_permissions(self) -> tuple[ActivePermission, ...]:
        with self._session_factory() as session:
            rows = session.execute(
                select(PermissionModel.code, PermissionModel.included_in_admin)
                .where(PermissionModel.discontinued.is_(False))
                .order_by(PermissionModel.code)
            )

            return tuple(ActivePermission(code, included) for code, included in rows)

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

    def list_roles_granting(
        self, permission_code: str, with_scope: bool | None = None
    ) -> tuple[str, ...]:
        statement = _active_role_permissions(RolePermissionModel.role_code).where(
            RolePermissionModel.permission_code == permission_code
        )
        if with_scope is False:
            statement = statement.where(RolePermissionModel.scope.is_(None))
        elif with_scope is True:
            statement = statement.where(
                RolePermissionModel.scope == PermissionScope.PROPERTY.value
            )

        with self._session_factory() as session:
            return tuple(session.scalars(statement.distinct()))

    def list_active_users_with_roles(
        self, role_codes: Sequence[str], property_id: str | None = None
    ) -> list[PropertyManagerCandidate]:
        conditions = [
            UserModel.status == UserStatus.ACTIVE.value,
            UserModel.id.in_(
                select(UserRoleModel.user_id).where(UserRoleModel.role_code.in_(role_codes))
            ),
        ]
        if property_id is not None:
            conditions.append(
                UserModel.id.in_(
                    select(UserOfficialLinkModel.user_id).where(
                        UserOfficialLinkModel.property_id == property_id
                    )
                )
            )

        with self._session_factory() as session:
            # O vinculo oficial e opcional: sem ele, o candidato vem sem propriedade e cargo
            # (SPEC-013, research D10).
            rows = session.execute(
                select(
                    UserModel,
                    UserOfficialLinkModel.property_id,
                    UserOfficialLinkModel.job_title_id,
                )
                .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
                .where(*conditions)
            ).all()

            return [
                PropertyManagerCandidate(
                    user_id=user.id,
                    # Mesma regra do `UserLink`: nulo so quando nao ha nome nenhum.
                    name=f"{user.first_name or ''} {user.last_name or ''}".strip() or None,
                    email=user.email,
                    property_id=property_id,
                    job_title_id=job_title_id,
                )
                for user, property_id, job_title_id in rows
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
            admin_access_changed: list[str] = []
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
                            included_in_admin=permission.included_in_admin,
                        )
                    )
                    included.append(permission.code)
                else:
                    model.description = permission.description
                    model.allowed_scopes = allowed_scopes
                    if model.included_in_admin != permission.included_in_admin:
                        model.included_in_admin = permission.included_in_admin
                        admin_access_changed.append(permission.code)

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

            # Os usuarios com o `admin` so sao lidos quando o acesso implicito dele mudou:
            # o cache de autorizacao deles precisa ser invalidado (SPEC-002).
            admin_user_ids: tuple[str, ...] = ()
            if admin_access_changed:
                admin_user_ids = tuple(
                    session.scalars(
                        select(UserRoleModel.user_id)
                        .where(UserRoleModel.role_code == ADMIN_ROLE_CODE)
                        .order_by(UserRoleModel.user_id)
                    )
                )

            change = CatalogChange(
                service=service,
                registered=len(incoming),
                included=tuple(sorted(included)),
                discontinued=tuple(discontinued),
                admin_access_changed=tuple(sorted(admin_access_changed)),
                admin_user_ids=admin_user_ids,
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

    def list_role_directory(self) -> tuple[RoleRef, ...]:
        """Perfis sem o `admin`, ordenados por `name` e `code`, sem as permissoes."""

        with self._session_factory() as session:
            rows = session.execute(
                select(RoleModel.code, RoleModel.name)
                .where(RoleModel.code != ADMIN_ROLE_CODE)
                .order_by(RoleModel.name, RoleModel.code)
            )

            return tuple(RoleRef(code, name) for code, name in rows)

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
                    included_in_admin=model.included_in_admin,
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

    def get_user_roles(self, user_id: str) -> tuple[RoleRef, ...] | None:
        with self._session_factory() as session:
            if session.get(UserModel, user_id) is None:
                return None

            return _user_role_refs(session, user_id)

    def replace_user_roles(
        self,
        user_id: str,
        role_codes: Sequence[str],
        admin_assign_allowed: bool,
        before_commit: Callable[[tuple[str, ...]], None],
    ) -> ReplaceUserRolesResult:
        with self._session_factory.begin() as session:
            is_postgres = session.get_bind().dialect.name == "postgresql"
            # Serializa substituicoes simultaneas dos perfis do mesmo usuario. So no PostgreSQL.
            if is_postgres:
                session.execute(
                    select(func.pg_advisory_xact_lock(func.hashtext(f"user-roles:{user_id}")))
                )
            # A retirada do `admin` pega a mesma trava global da inativacao, para duas reducoes
            # de administradores simultaneas (retiradas ou inativacoes) nao furarem o minimo.
            # Ela vem antes da trava da linha do usuario, na mesma ordem da inativacao (trava
            # global, depois a linha), para as duas nao se esperarem em deadlock. Os perfis
            # atuais ja podem ser lidos aqui: so quem tem a trava acima os altera.
            if (
                is_postgres
                and ADMIN_ROLE_CODE not in role_codes
                and session.scalar(
                    select(UserRoleModel.user_id).where(
                        UserRoleModel.user_id == user_id,
                        UserRoleModel.role_code == ADMIN_ROLE_CODE,
                    )
                )
                is not None
            ):
                session.execute(
                    select(func.pg_advisory_xact_lock(func.hashtext("user-inactivation")))
                )
            user = session.get(UserModel, user_id, with_for_update=True)
            if user is None:
                raise UserNotFoundError
            # A lista chega sem repeticao do schema; `dict.fromkeys` so garante a ordem.
            requested = list(dict.fromkeys(role_codes))
            if not requested:
                raise UserWithoutRolesError

            existing = set(
                session.scalars(select(RoleModel.code).where(RoleModel.code.in_(requested)))
            )
            if any(code not in existing for code in requested):
                raise InvalidFieldError("roles")

            current = set(
                session.scalars(
                    select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id)
                )
            )
            new_set = set(requested)
            admin_added = ADMIN_ROLE_CODE in new_set and ADMIN_ROLE_CODE not in current
            admin_removed = ADMIN_ROLE_CODE in current and ADMIN_ROLE_CODE not in new_set
            if (admin_added or admin_removed) and not admin_assign_allowed:
                raise PermissionDeniedError(ADMIN_ROLE_ASSIGN)

            if user.status in _ROLE_CHANGE_BLOCKED_STATUSES:
                raise UserInvalidStateError

            # So os administradores `active` contam para o minimo (ADR-030).
            if admin_removed and user.status == UserStatus.ACTIVE.value:
                active_admins = (
                    session.scalar(
                        select(func.count())
                        .select_from(UserModel)
                        .where(
                            UserModel.status == UserStatus.ACTIVE.value,
                            UserModel.id.in_(
                                select(UserRoleModel.user_id).where(
                                    UserRoleModel.role_code == ADMIN_ROLE_CODE
                                )
                            ),
                        )
                    )
                    or 0
                )
                if active_admins - 1 < ADMIN_MINIMUM:
                    raise AdminMinimumError

            session.execute(delete(UserRoleModel).where(UserRoleModel.user_id == user_id))
            session.add_all(
                UserRoleModel(user_id=user_id, role_code=code) for code in requested
            )
            session.flush()
            result = ReplaceUserRolesResult(
                roles=_user_role_refs(session, user_id),
                added=tuple(sorted(new_set - current)),
                removed=tuple(sorted(current - new_set)),
            )
            before_commit((user_id,))

            return result


# Situacoes que recusam a troca de perfis (`USER_INVALID_STATE`, contrato de Usuarios).
_ROLE_CHANGE_BLOCKED_STATUSES = frozenset(
    {UserStatus.INACTIVE.value, UserStatus.INVITATION_CANCELLED.value}
)


def _user_role_refs(session: Session, user_id: str) -> tuple[RoleRef, ...]:
    """Perfis do usuario, com nome, ordenados por `name` e `code`."""

    rows = session.execute(
        select(RoleModel.code, RoleModel.name)
        .join(UserRoleModel, UserRoleModel.role_code == RoleModel.code)
        .where(UserRoleModel.user_id == user_id)
        .order_by(RoleModel.name, RoleModel.code)
    )

    return tuple(RoleRef(code, name) for code, name in rows)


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
