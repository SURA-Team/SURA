"""Repositorio PostgreSQL dos perfis do cargo (TASK-USER-010)."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import InvalidFieldError
from users_api.domain.job_title_roles import RoleRef
from users_api.infrastructure.database import JobTitleRoleModel, RoleModel


class PostgresJobTitleRolesRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_roles(self, job_title_id: str) -> tuple[RoleRef, ...]:
        with self._session_factory() as session:
            return _roles_of(session, job_title_id)

    def role_protection(self, codes: Sequence[str]) -> dict[str, bool]:
        with self._session_factory() as session:
            rows = session.execute(
                select(RoleModel.code, RoleModel.protected).where(RoleModel.code.in_(codes))
            )
            return {code: protected for code, protected in rows}

    def replace(self, job_title_id: str, codes: Sequence[str]) -> tuple[RoleRef, ...]:
        """Troca a lista inteira, numa so transacao. Nao toca nos perfis dos usuarios."""

        try:
            with self._session_factory.begin() as session:
                # Serializa substituicoes simultaneas do mesmo cargo: em READ COMMITTED, o
                # DELETE da segunda nao veria as linhas da primeira, e o INSERT violaria a
                # chave. So no PostgreSQL.
                if session.get_bind().dialect.name == "postgresql":
                    session.execute(
                        select(
                            func.pg_advisory_xact_lock(func.hashtext(f"job-title-roles:{job_title_id}"))
                        )
                    )
                session.execute(
                    delete(JobTitleRoleModel).where(JobTitleRoleModel.job_title_id == job_title_id)
                )
                session.add_all(
                    JobTitleRoleModel(job_title_id=job_title_id, role_code=code) for code in codes
                )
                session.flush()

                return _roles_of(session, job_title_id)
        except IntegrityError as exc:
            # O perfil foi removido entre a validacao e a gravacao: a FK de `roles.code`
            # recusa, a transacao volta atras e nada muda.
            raise InvalidFieldError("roles") from exc


def _roles_of(session: Session, job_title_id: str) -> tuple[RoleRef, ...]:
    rows = session.execute(
        select(RoleModel.code, RoleModel.name)
        .join(JobTitleRoleModel, JobTitleRoleModel.role_code == RoleModel.code)
        .where(JobTitleRoleModel.job_title_id == job_title_id)
        .order_by(RoleModel.code)
    )

    return tuple(RoleRef(code=code, name=name) for code, name in rows)
