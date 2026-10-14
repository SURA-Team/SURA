"""Repositorio PostgreSQL do catalogo de cargos."""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import JobTitleAlreadyExistsError
from org_api.application.ports.job_title_repository import (
    JobTitlePage,
    JobTitleQuery,
    JobTitleSortBy,
)
from org_api.domain.job_title import JobTitle
from org_api.infrastructure.database.models import JobTitleModel


class PostgresJobTitleRepository:
    """Persistencia SQLAlchemy sincrona dos cargos."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, job_title: JobTitle) -> None:
        try:
            with self._session_factory.begin() as session:
                model = session.get(JobTitleModel, job_title.job_title_id)
                if model is None:
                    session.add(JobTitleModel.create(job_title))
                else:
                    model.update_from_domain(job_title)
        except IntegrityError as exc:
            # A restricao de nome normalizado unico cobre o cadastro simultaneo do mesmo nome.
            raise JobTitleAlreadyExistsError from exc

    def get_by_id(self, job_title_id: str) -> JobTitle | None:
        with self._session_factory() as session:
            model = session.get(JobTitleModel, job_title_id)
            return model.to_domain() if model is not None else None

    def get_by_name_key(self, name_key: str) -> JobTitle | None:
        with self._session_factory() as session:
            model = session.scalars(
                select(JobTitleModel).where(JobTitleModel.name_key == name_key)
            ).first()
            return model.to_domain() if model is not None else None

    def list_page(self, query: JobTitleQuery) -> JobTitlePage:
        conditions = [JobTitleModel.status == query.status.value]
        if query.search:
            # Escapa % e _ para que a busca trate o texto digitado como texto, nao como padrao.
            escaped = (
                query.search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            conditions.append(JobTitleModel.name.ilike(f"%{escaped}%", escape="\\"))

        with self._session_factory() as session:
            total_items = (
                session.scalar(select(func.count()).select_from(JobTitleModel).where(*conditions))
                or 0
            )
            models = session.scalars(
                select(JobTitleModel)
                .where(*conditions)
                .order_by(*_order_by(query))
                .offset(query.offset)
                .limit(query.limit)
            ).all()

            return JobTitlePage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )

    def delete(self, job_title_id: str) -> None:
        with self._session_factory.begin() as session:
            session.execute(delete(JobTitleModel).where(JobTitleModel.id == job_title_id))


def _order_by(query: JobTitleQuery):
    if query.sort_by is JobTitleSortBy.CREATED_AT:
        column = JobTitleModel.created_at
    else:
        column = func.lower(JobTitleModel.name)

    primary = column.desc() if query.descending else column.asc()
    tie_breaker = JobTitleModel.id.desc() if query.descending else JobTitleModel.id.asc()

    return (primary, tie_breaker)
