"""Repositorio PostgreSQL de setores."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import PreconditionFailedError, SectorAlreadyExistsError
from org_api.application.ports.sector_repository import SectorPage
from org_api.domain.sector import Sector, SectorStatus
from org_api.infrastructure.database.models.sector import SectorModel

_ACTIVE = SectorModel.status == SectorStatus.ACTIVE.value
_LISTING_ORDER = (SectorModel.normalized_name, SectorModel.id)


class PostgresSectorRepository:
    """Persistencia SQLAlchemy sincrona dos setores."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, sector: Sector) -> None:

        try:
            with self._session_factory.begin() as session:
                # A linha fica bloqueada ate o fim da transacao: duas escritas a partir da
                # mesma versao nao passam juntas pela comparacao (ADR-017).
                model = session.get(SectorModel, sector.sector_id, with_for_update=True)
                if model is None:
                    session.add(SectorModel.create(sector))
                else:
                    if model.version != sector.version - 1:
                        raise PreconditionFailedError
                    model.update_from_domain(sector)
        except IntegrityError as exc:
            # A restricao unica de normalized_name cobre o cadastro simultaneo do mesmo
            # nome, com outra caixa ou outro acento.
            raise SectorAlreadyExistsError from exc

    def get_by_id(self, sector_id: str) -> Sector | None:
        with self._session_factory() as session:
            model = session.get(SectorModel, sector_id)
            return model.to_domain() if model is not None else None

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        with self._session_factory() as session:
            model = session.scalars(
                select(SectorModel).where(SectorModel.normalized_name == normalized_name)
            ).first()
            return model.to_domain() if model is not None else None

    def list_page(self, offset: int, limit: int) -> SectorPage:
        with self._session_factory() as session:
            total_items = (
                session.scalar(select(func.count()).select_from(SectorModel).where(_ACTIVE)) or 0
            )
            models = session.scalars(
                select(SectorModel)
                .where(_ACTIVE)
                .order_by(*_LISTING_ORDER)
                .offset(offset)
                .limit(limit)
            ).all()

            return SectorPage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )
