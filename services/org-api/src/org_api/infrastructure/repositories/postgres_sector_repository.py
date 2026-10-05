"""Repositorio PostgreSQL de setores."""

from __future__ import annotations

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import SectorAlreadyExistsError
from org_api.application.ports.sector_repository import SectorPage
from org_api.domain.audit import AuditEvent
from org_api.domain.sector import Sector, SectorStatus
from org_api.infrastructure.database.models.sector import SectorModel
from org_api.infrastructure.repositories.postgres_audit_repository import (
    safe_audit_event_model,
)

_INACTIVE_LAST = case((SectorModel.status == SectorStatus.INACTIVE.value, 1), else_=0)
_LISTING_ORDER = (_INACTIVE_LAST, SectorModel.normalized_name, SectorModel.id)


class PostgresSectorRepository:
    """Persistencia SQLAlchemy sincrona dos setores."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, sector: Sector, audit_event: AuditEvent | None = None) -> None:
        """Grava o setor e o evento de auditoria na mesma transacao."""

        try:
            with self._session_factory.begin() as session:
                model = session.get(SectorModel, sector.sector_id)
                if model is None:
                    session.add(SectorModel.create(sector))
                else:
                    model.update_from_domain(sector)

                if audit_event is not None:
                    session.add(safe_audit_event_model(audit_event))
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
            total_items = session.scalar(select(func.count()).select_from(SectorModel)) or 0
            models = session.scalars(
                select(SectorModel).order_by(*_LISTING_ORDER).offset(offset).limit(limit)
            ).all()

            return SectorPage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )
