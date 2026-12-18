"""Repositorio PostgreSQL de setores."""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import (
    PreconditionFailedError,
    SectorAlreadyExistsError,
)
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.sector_repository import SectorPage, SectorQuery
from org_api.domain.sector import Sector
from org_api.infrastructure.database.models import (
    SectorJobTitleModel,
    SectorJobTitleVersionModel,
    SectorModel,
)


class PostgresSectorRepository:
    """Persistencia SQLAlchemy sincrona dos setores."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, sector: Sector) -> None:
        try:
            with self._session_factory.begin() as session:
                _write(session, sector)
        except IntegrityError as exc:
            # A restricao unica de normalized_name cobre o cadastro simultaneo do mesmo
            # nome, com outra caixa ou outro acento.
            raise SectorAlreadyExistsError from exc

    def inactivate(self, sector: Sector, before_commit: Callable[[], None]) -> int:
        """Trava o setor, depois a versao da lista, e confirma so depois do `before_commit`.

        A ordem e a da substituicao da lista de cargos, que bloqueia o setor para leitura e
        exige que esteja ativo: as duas se serializam na linha do setor. O vinculo por tipo
        de propriedade faz o mesmo (`_lock_active_sectors`): ou gravou antes, e
        `before_commit` o le, ou espera esta transacao e encontra o setor inativo.
        """

        try:
            with self._session_factory.begin() as session:
                _write(session, sector)
                removed = _clear_job_titles(session, sector.sector_id)
                # As restricoes do banco aparecem no `flush`, antes do cancelamento dos
                # convites, que nao se desfaz (SPEC-010, D1).
                session.flush()
                before_commit()
        except IntegrityError as exc:
            raise SectorAlreadyExistsError from exc

        return removed

    def get_by_id(self, sector_id: str) -> Sector | None:
        with self._session_factory() as session:
            model = session.get(SectorModel, sector_id)
            return model.to_domain() if model is not None else None

    def get_by_ids(self, sector_ids: tuple[str, ...]) -> dict[str, Sector]:
        if not sector_ids:
            return {}

        with self._session_factory() as session:
            models = session.scalars(select(SectorModel).where(SectorModel.id.in_(sector_ids)))
            return {model.id: model.to_domain() for model in models}

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        with self._session_factory() as session:
            model = session.scalars(
                select(SectorModel).where(SectorModel.normalized_name == normalized_name)
            ).first()
            return model.to_domain() if model is not None else None

    def list_page(self, query: SectorQuery) -> SectorPage:
        conditions = _conditions(query)

        with self._session_factory() as session:
            total_items = (
                session.scalar(select(func.count()).select_from(SectorModel).where(*conditions))
                or 0
            )
            models = session.scalars(
                select(SectorModel)
                .where(*conditions)
                .order_by(*_order_by(query))
                .offset(query.offset)
                .limit(query.limit)
            ).all()

            return SectorPage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )


def _write(session: Session, sector: Sector) -> None:
    """Grava o setor, com a linha bloqueada ate o fim da transacao.

    Assim duas escritas a partir da mesma versao nao passam juntas pela comparacao (ADR-017).
    """

    model = session.get(SectorModel, sector.sector_id, with_for_update=True)
    if model is None:
        session.add(SectorModel.create(sector))
        return

    if model.version != sector.version - 1:
        raise PreconditionFailedError
    model.update_from_domain(sector)


def _clear_job_titles(session: Session, sector_id: str) -> int:
    """Esvazia a lista de cargos do setor e sobe a versao dela; devolve quantos sairam (D8)."""

    version_row = session.get(SectorJobTitleVersionModel, sector_id, with_for_update=True)
    if version_row is None:
        # Sem linha, a lista esta na versao 1.
        session.add(SectorJobTitleVersionModel(sector_id=sector_id, version=2))
    else:
        version_row.version += 1

    return session.execute(
        delete(SectorJobTitleModel).where(SectorJobTitleModel.sector_id == sector_id)
    ).rowcount


def _escape_like(text: str) -> str:
    """Escapa % e _ para que a busca trate o texto digitado como texto, nao como padrao."""

    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _conditions(query: SectorQuery) -> list:
    conditions = []

    # Vazio: sem filtro de situacao, como `status=all` (SPEC-006, D1).
    if query.statuses:
        conditions.append(SectorModel.status.in_([status.value for status in query.statuses]))

    if query.sector_type is not None:
        conditions.append(SectorModel.type == query.sector_type.value)

    if query.sector_ids is not None:
        conditions.append(SectorModel.id.in_(query.sector_ids))

    if query.search_text is not None:
        conditions.append(
            SectorModel.normalized_name.like(f"%{_escape_like(query.search_text)}%", escape="\\")
        )

    return conditions


def _order_by(query: SectorQuery):
    column = (
        SectorModel.created_at
        if query.sort_by is ListSortBy.CREATED_AT
        else SectorModel.normalized_name
    )
    primary = column.desc() if query.descending else column.asc()
    tie_breaker = SectorModel.id.desc() if query.descending else SectorModel.id.asc()

    return (primary, tie_breaker)
