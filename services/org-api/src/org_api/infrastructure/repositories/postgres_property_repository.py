"""Repositorio PostgreSQL de propriedades."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from datetime import UTC, datetime

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import (
    PreconditionFailedError,
    PropertyAlreadyExistsError,
)
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_repository import PropertyPage, PropertyQuery
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property import Property, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment, order_managers
from org_api.domain.status_filter import StatusFilter
from org_api.infrastructure.database.models import PropertyManagerModel, PropertyModel
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)
from org_api.infrastructure.repositories.postgres_property_sector_manager_repository import (
    end_sector_lists,
)

# Restricao de CNPJ unico, criada sem nome pela migration 20261005_org008a: o nome e o
# padrao do PostgreSQL. O SQLite dos testes unitarios nao da o nome, so a coluna na
# mensagem.
_DOCUMENT_UNIQUE = "properties_document_key"
_DOCUMENT_COLUMN = "properties.document"


def _is_document_conflict(exc: IntegrityError) -> bool:
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if constraint is not None:
        return constraint == _DOCUMENT_UNIQUE
    return _DOCUMENT_COLUMN in str(exc.orig)
_LISTING_ORDER = (func.lower(PropertyModel.name), PropertyModel.id)
_NOT_INACTIVE = PropertyModel.status != PropertyStatus.INACTIVE.value


class PostgresPropertyRepository:
    """Persistencia SQLAlchemy sincrona das propriedades."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(
        self,
        prop: Property,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> None:
        try:
            with self._session_factory.begin() as session:
                previous = save_property(session, prop)
                PostgresHistoryRepository.append(session, history(previous, prop))
                if before_commit is not None:
                    # As restricoes do banco aparecem no `flush`, antes do cancelamento dos
                    # convites, que nao se desfaz (SPEC-010, D1).
                    session.flush()
                    before_commit()
        except IntegrityError as exc:
            # A restricao de CNPJ unico cobre o cadastro simultaneo do mesmo CNPJ. Outra
            # violacao, como a de `property_managers`, segue como erro, para nao virar
            # "CNPJ ja cadastrado" (revisao do QA no #150).
            if not _is_document_conflict(exc):
                raise
            raise PropertyAlreadyExistsError from exc

    def inactivate(
        self,
        prop: Property,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> tuple[EndedSectorManagers, ...]:
        """A propriedade inativa, o fim dos responsaveis dos setores e o historico, numa
        transacao."""

        with self._session_factory.begin() as session:
            previous = save_property(session, prop)
            ended = end_sector_lists(session, property_id=prop.property_id)
            PostgresHistoryRepository.append(session, history(previous, prop, ended))
            if before_commit is not None:
                # Por ultimo: so o cancelamento dos convites, que nao se desfaz, vem depois
                # de tudo o que pode falhar no banco (SPEC-010, D1).
                session.flush()
                before_commit()
            return ended

    def get_by_id(self, property_id: str) -> Property | None:
        with self._session_factory() as session:
            model = session.get(PropertyModel, property_id)
            return _to_domain(session, [model])[0] if model is not None else None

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
            return _to_domain(session, [model])[0] if model is not None else None

    def list_by_manager(self, user_id: str) -> tuple[Property, ...]:
        """Propriedades em que o usuario e responsavel, para a transferencia e a
        inativacao (SPEC-013, research D6), pelo indice em `property_managers.user_id`."""

        with self._session_factory() as session:
            models = session.scalars(
                select(PropertyModel)
                .join(PropertyManagerModel, PropertyManagerModel.property_id == PropertyModel.id)
                .where(PropertyManagerModel.user_id == user_id)
                .order_by(*_LISTING_ORDER)
            ).all()

            return _to_domain(session, models)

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

            return PropertyPage(items=_to_domain(session, models), total_items=total_items)

    def list_selectable(self) -> tuple[Property, ...]:
        with self._session_factory() as session:
            models = session.scalars(
                select(PropertyModel).where(_NOT_INACTIVE).order_by(*_LISTING_ORDER)
            ).all()

            return _to_domain(session, models)

    def list_by_type(self, property_type: PropertyType) -> tuple[Property, ...]:
        """Todas as propriedades do tipo, inclusive as inativas (TASK-USER-012)."""

        with self._session_factory() as session:
            models = session.scalars(
                select(PropertyModel)
                .where(PropertyModel.type == property_type.value)
                .order_by(*_LISTING_ORDER)
            ).all()

            return _to_domain(session, models)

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


def save_property(session: Session, prop: Property) -> Property | None:
    """Grava a propriedade e a lista de responsaveis na transacao recebida (SPEC-013).

    A linha da propriedade fica bloqueada ate o fim da transacao: duas escritas a partir
    da mesma versao nao passam juntas pela comparacao (ADR-017). A lista guarda so os
    responsaveis em vigor; o encerramento fica no historico e na auditoria (research D2).

    Devolve a propriedade anterior, lida com a linha bloqueada, para o historico de quem
    chama (SPEC-012, D3); None quando ela e nova.
    """

    previous = None
    model = session.get(PropertyModel, prop.property_id, with_for_update=True)
    if model is None:
        session.add(PropertyModel.create(prop))
        session.flush()
    else:
        if model.version != prop.version - 1:
            raise PreconditionFailedError
        previous = _to_domain(session, [model])[0]
        model.update_from_domain(prop)

    session.execute(
        delete(PropertyManagerModel).where(PropertyManagerModel.property_id == prop.property_id)
    )
    # Remocoes antes das insercoes: o indice unico parcial do principal nunca ve o
    # principal antigo e o novo ao mesmo tempo.
    session.flush()
    for manager in prop.data.managers:
        session.add(
            PropertyManagerModel(
                property_id=prop.property_id,
                user_id=manager.user_id,
                is_primary=manager.primary,
                started_at=manager.started_at or prop.updated_at,
            )
        )

    return previous


def _to_domain(session: Session, models: Sequence[PropertyModel]) -> tuple[Property, ...]:
    """Monta as propriedades com os responsaveis, lidos numa so consulta (SPEC-013, T013)."""

    managers = _managers_by_property(session, [model.id for model in models])

    return tuple(model.to_domain(managers.get(model.id, ())) for model in models)


def _managers_by_property(
    session: Session, property_ids: Iterable[str]
) -> dict[str, tuple[PropertyManagerAssignment, ...]]:
    ids = list(property_ids)
    if not ids:
        return {}

    rows = session.scalars(
        select(PropertyManagerModel).where(PropertyManagerModel.property_id.in_(ids))
    ).all()
    grouped: dict[str, list[PropertyManagerAssignment]] = {}
    for row in rows:
        grouped.setdefault(row.property_id, []).append(
            PropertyManagerAssignment(
                user_id=row.user_id,
                primary=row.is_primary,
                started_at=_ensure_aware_utc(row.started_at),
            )
        )

    return {property_id: order_managers(items) for property_id, items in grouped.items()}


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _escape_like(text: str) -> str:
    """Escapa % e _ para que a busca trate o texto digitado como texto, nao como padrao."""

    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _conditions(query: PropertyQuery) -> list:
    conditions = []

    # Sem `status`, as inativas ficam de fora; `all` nao filtra a situacao (DEC-012).
    if query.status is None:
        conditions.append(_NOT_INACTIVE)
    elif query.status is not StatusFilter.ALL:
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
