"""Repositorio PostgreSQL de propriedades."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import PropertyAlreadyExistsError
from org_api.application.ports.property_repository import PropertyPage
from org_api.domain.audit import AuditEvent
from org_api.domain.property import Property, PropertyStatus
from org_api.infrastructure.database.models import PropertyModel
from org_api.infrastructure.repositories.postgres_audit_repository import (
    safe_audit_event_model,
)

_LISTING_ORDER = (func.lower(PropertyModel.name), PropertyModel.id)
_NOT_INACTIVE = PropertyModel.status != PropertyStatus.INACTIVE.value


class PostgresPropertyRepository:
    """Persistencia SQLAlchemy sincrona das propriedades."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, prop: Property, audit_event: AuditEvent | None = None) -> None:
        """Grava a propriedade e o evento de auditoria na mesma transacao."""

        try:
            with self._session_factory.begin() as session:
                model = session.get(PropertyModel, prop.property_id)
                if model is None:
                    session.add(PropertyModel.create(prop))
                else:
                    model.update_from_domain(prop)

                if audit_event is not None:
                    session.add(safe_audit_event_model(audit_event))
        except IntegrityError as exc:
            # A restricao de CNPJ unico cobre o cadastro simultaneo do mesmo CNPJ.
            raise PropertyAlreadyExistsError from exc

    def get_by_id(self, property_id: str) -> Property | None:
        with self._session_factory() as session:
            model = session.get(PropertyModel, property_id)
            return model.to_domain() if model is not None else None

    def get_by_document(self, document: str) -> Property | None:
        with self._session_factory() as session:
            model = session.scalars(
                select(PropertyModel).where(PropertyModel.document == document)
            ).first()
            return model.to_domain() if model is not None else None

    def list_page(self, offset: int, limit: int) -> PropertyPage:
        with self._session_factory() as session:
            total_items = (
                session.scalar(
                    select(func.count()).select_from(PropertyModel).where(_NOT_INACTIVE)
                )
                or 0
            )
            models = session.scalars(
                select(PropertyModel)
                .where(_NOT_INACTIVE)
                .order_by(*_LISTING_ORDER)
                .offset(offset)
                .limit(limit)
            ).all()

            return PropertyPage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )

    def list_selectable(self) -> tuple[Property, ...]:
        with self._session_factory() as session:
            models = session.scalars(
                select(PropertyModel).where(_NOT_INACTIVE).order_by(*_LISTING_ORDER)
            ).all()

            return tuple(model.to_domain() for model in models)
