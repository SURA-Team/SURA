"""Repositorio PostgreSQL de propriedades."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import (
    PreconditionFailedError,
    PropertyAlreadyExistsError,
)
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_repository import PropertyPage, PropertyQuery
from org_api.domain.property import Property, PropertyStatus, PropertyType
from org_api.infrastructure.database.models import PropertyModel

_LISTING_ORDER = (func.lower(PropertyModel.name), PropertyModel.id)
_NOT_INACTIVE = PropertyModel.status != PropertyStatus.INACTIVE.value


class PostgresPropertyRepository:
    """Persistencia SQLAlchemy sincrona das propriedades."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, prop: Property) -> None:

        try:
            with self._session_factory.begin() as session:
                # A linha fica bloqueada ate o fim da transacao: duas escritas a partir da
                # mesma versao nao passam juntas pela comparacao (ADR-017).
                model = session.get(PropertyModel, prop.property_id, with_for_update=True)
                if model is None:
                    session.add(PropertyModel.create(prop))
                else:
                    if model.version != prop.version - 1:
                        raise PreconditionFailedError
                    model.update_from_domain(prop)
        except IntegrityError as exc:
            # A restricao de CNPJ unico cobre o cadastro simultaneo do mesmo CNPJ.
            raise PropertyAlreadyExistsError from exc

    def get_by_id(self, property_id: str) -> Property | None:
        with self._session_factory() as session:
            model = session.get(PropertyModel, property_id)
            return model.to_domain() if model is not None else None

    def get_by_ids(self, property_ids: tuple[str, ...]) -> dict[str, Property]:
        if not property_ids:
            return {}

        with self._session_factory() as session:
            models = session.scalars(
                select(PropertyModel).where(PropertyModel.id.in_(property_ids))
            )
            return {model.id: model.to_domain() for model in models}

    def get_by_document(self, document: str) -> Property | None:
        with self._session_factory() as session:
            model = session.scalars(
                select(PropertyModel).where(PropertyModel.document == document)
            ).first()
            return model.to_domain() if model is not None else None

    def list_page(self, query: PropertyQuery) -> PropertyPage:
        conditions = _conditions(query)

        with self._session_factory() as session:
            total_items = (
                session.scalar(select(func.count()).select_from(PropertyModel).where(*conditions))
                or 0
            )
            models = session.scalars(
                select(PropertyModel)
                .where(*conditions)
                .order_by(*_order_by(query))
                .offset(query.offset)
                .limit(query.limit)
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

    def list_by_type(self, property_type: PropertyType) -> tuple[Property, ...]:
        """Todas as propriedades do tipo, inclusive as inativas (TASK-USER-012)."""

        with self._session_factory() as session:
            models = session.scalars(
                select(PropertyModel)
                .where(PropertyModel.type == property_type.value)
                .order_by(*_LISTING_ORDER)
            ).all()

            return tuple(model.to_domain() for model in models)

    def count_by_type(self) -> dict[PropertyType, int]:
        with self._session_factory() as session:
            rows = session.execute(
                select(PropertyModel.type, func.count())
                .where(_NOT_INACTIVE)
                .group_by(PropertyModel.type)
            ).all()

        counts = dict.fromkeys(PropertyType, 0)
        for property_type, count in rows:
            counts[PropertyType(property_type)] = count

        return counts


def _escape_like(text: str) -> str:
    """Escapa % e _ para que a busca trate o texto digitado como texto, nao como padrao."""

    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _conditions(query: PropertyQuery) -> list:
    conditions = []

    if query.status is None:
        conditions.append(_NOT_INACTIVE)
    else:
        conditions.append(PropertyModel.status == query.status.value)

    if query.property_type is not None:
        conditions.append(PropertyModel.type == query.property_type.value)

    if query.state_codes is not None:
        conditions.append(PropertyModel.state_code.in_(query.state_codes))

    if query.property_ids is not None:
        conditions.append(PropertyModel.id.in_(query.property_ids))

    if query.search_text is not None:
        matches = [
            PropertyModel.normalized_name.like(f"%{_escape_like(query.search_text)}%", escape="\\")
        ]
        if query.document_digits is not None:
            matches.append(
                PropertyModel.document.like(f"%{_escape_like(query.document_digits)}%", escape="\\")
            )
        conditions.append(or_(*matches))

    return conditions


def _order_by(query: PropertyQuery):
    if query.sort_by is ListSortBy.CREATED_AT:
        column = PropertyModel.created_at
    else:
        column = func.lower(PropertyModel.name)

    primary = column.desc() if query.descending else column.asc()
    tie_breaker = PropertyModel.id.desc() if query.descending else PropertyModel.id.asc()

    return (primary, tie_breaker)
