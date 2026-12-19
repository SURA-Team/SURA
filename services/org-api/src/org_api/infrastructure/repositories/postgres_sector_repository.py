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
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.sector_repository import SectorPage, SectorQuery
from org_api.domain.history import HistoryReference
from org_api.domain.sector import Sector
from org_api.infrastructure.database.models import (
    SectorJobTitleModel,
    SectorJobTitleVersionModel,
    SectorModel,
)
from org_api.infrastructure.repositories.integrity_errors import violates
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)
from org_api.infrastructure.repositories.postgres_sector_job_title_repository import (
    links_before,
    lock_sector_lists_of,
)

# Restricao do nome unico, criada sem nome pela migration 20261005_org009a: o nome e o padrao
# do PostgreSQL.
_NAME_UNIQUE = "sectors_normalized_name_key"


class PostgresSectorRepository:
    """Persistencia SQLAlchemy sincrona dos setores."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(
        self,
        sector: Sector,
        history: HistoryWriter,
        check: Callable[[], None] | None = None,
    ) -> None:
        try:
            with self._session_factory.begin() as session:
                previous = _write(session, sector, check)
                PostgresHistoryRepository.append(session, history(previous, sector))
        except IntegrityError as exc:
            # A restricao unica de normalized_name cobre o cadastro simultaneo do mesmo
            # nome, com outra caixa ou outro acento. Outra violacao, como a do historico,
            # segue como erro.
            if not violates(exc, _NAME_UNIQUE, "sectors.normalized_name"):
                raise
            raise SectorAlreadyExistsError from exc

    def inactivate(
        self,
        sector: Sector,
        history: HistoryWriter,
        before_commit: Callable[[], None],
    ) -> int:
        """Trava o setor, depois a versao da lista, e confirma so depois do `before_commit`.

        A ordem e a da substituicao da lista de cargos, que bloqueia o setor para leitura e
        exige que esteja ativo: as duas se serializam na linha do setor. O vinculo por tipo
        de propriedade faz o mesmo (`_lock_active_sectors`): ou gravou antes, e
        `before_commit` o le, ou espera esta transacao e encontra o setor inativo.
        """

        try:
            with self._session_factory.begin() as session:
                previous = _write(session, sector)
                removed, links = _clear_job_titles(session, sector.sector_id)
                PostgresHistoryRepository.append(session, history(previous, sector, *links))
                # As restricoes do banco aparecem no `flush`, antes do cancelamento dos
                # convites, que nao se desfaz (SPEC-010, D1).
                session.flush()
                before_commit()
        except IntegrityError as exc:
            if not violates(exc, _NAME_UNIQUE, "sectors.normalized_name"):
                raise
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


def _write(
    session: Session, sector: Sector, check: Callable[[], None] | None = None
) -> Sector | None:
    """Grava o setor, com a linha bloqueada ate o fim da transacao, e devolve o anterior.

    Assim duas escritas a partir da mesma versao nao passam juntas pela comparacao (ADR-017).
    `check` roda com a linha do setor bloqueada para escrita. O vinculo por tipo bloqueia os
    setores para leitura e exige que estejam ativos (`_lock_active_sectors`): ou o vinculo
    gravou antes, e `check` o le, ou ele espera esta transacao e encontra o setor inativo.
    """

    model = session.get(SectorModel, sector.sector_id, with_for_update=True)
    if model is None:
        session.add(SectorModel.create(sector))
        return None

    if model.version != sector.version - 1:
        raise PreconditionFailedError
    if check is not None:
        check()
    previous = model.to_domain()
    model.update_from_domain(sector)

    return previous


def _clear_job_titles(
    session: Session, sector_id: str
) -> tuple[int, tuple[tuple[HistoryReference, ...], dict[str, list[HistoryReference]]]]:
    """Esvazia a lista de cargos do setor e sobe a versao dela (D8).

    Devolve quantos sairam e o que o historico precisa: os cargos retirados, com o nome, e os
    setores em que cada um estava antes.
    """

    version_row = session.get(SectorJobTitleVersionModel, sector_id, with_for_update=True)
    if version_row is None:
        # Sem linha, a lista esta na versao 1.
        session.add(SectorJobTitleVersionModel(sector_id=sector_id, version=2))
    else:
        version_row.version += 1

    job_title_ids = tuple(
        session.scalars(
            select(SectorJobTitleModel.job_title_id)
            .where(SectorJobTitleModel.sector_id == sector_id)
            .order_by(SectorJobTitleModel.position)
        )
    )
    # A mesma ordem de travas da substituicao da lista: setor, versao e cargos.
    lock_sector_lists_of(session, job_title_ids)
    _, previous, _, previous_sectors = links_before(session, sector_id, job_title_ids, ())
    session.execute(delete(SectorJobTitleModel).where(SectorJobTitleModel.sector_id == sector_id))

    return len(job_title_ids), (previous, previous_sectors)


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
