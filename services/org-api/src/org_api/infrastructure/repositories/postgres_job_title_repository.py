"""Repositorio PostgreSQL do catalogo de cargos."""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import JobTitleAlreadyExistsError, JobTitleInUseError
from org_api.application.ports.job_title_repository import (
    JobTitlePage,
    JobTitleQuery,
    JobTitleSortBy,
)
from org_api.domain.job_title import JobTitle
from org_api.infrastructure.database.models import JobTitleModel, SectorJobTitleModel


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

    def get_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitle]:
        if not job_title_ids:
            return {}

        with self._session_factory() as session:
            models = session.scalars(
                select(JobTitleModel).where(JobTitleModel.id.in_(job_title_ids))
            )
            return {model.id: model.to_domain() for model in models}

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
        if query.job_title_ids is not None:
            conditions.append(JobTitleModel.id.in_(sorted(query.job_title_ids)))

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
        """Apaga o cargo; o que entrou na lista de um setor depois da conferencia do uso e recusado.

        O servico confere o uso antes, fora desta transacao. Se outra requisicao colocar o
        cargo na lista de um setor nesse intervalo, a chave estrangeira de
        `sector_job_titles` recusa a exclusao, e a resposta e a mesma do cargo em uso
        (HTTP 409 `JOB_TITLE_IN_USE`), em vez de um erro inesperado (TASK-ORG-010). A
        violacao de qualquer outra restricao segue como erro, para nao esconder a causa.
        """

        try:
            with self._session_factory.begin() as session:
                session.execute(delete(JobTitleModel).where(JobTitleModel.id == job_title_id))
        except IntegrityError as exc:
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint != _SECTOR_LIST_FK:
                raise

            with self._session_factory() as session:
                sectors_count = session.scalar(
                    select(func.count())
                    .select_from(SectorJobTitleModel)
                    .where(SectorJobTitleModel.job_title_id == job_title_id)
                )
            raise JobTitleInUseError(sectors_count or 0, 0) from exc


# Chave estrangeira de `sector_job_titles` para `job_titles` (migration 20261020_org010a).
_SECTOR_LIST_FK = "fk_sector_job_titles_job_title_id_job_titles"


def _order_by(query: JobTitleQuery):
    if query.sort_by is JobTitleSortBy.CREATED_AT:
        column = JobTitleModel.created_at
    else:
        column = func.lower(JobTitleModel.name)

    primary = column.desc() if query.descending else column.asc()
    tie_breaker = JobTitleModel.id.desc() if query.descending else JobTitleModel.id.asc()

    return (primary, tie_breaker)
