"""Repositorio PostgreSQL dos setores vinculados a cada tipo de propriedade (ADR-017)."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import PreconditionFailedError
from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors
from org_api.infrastructure.database.models import (
    PropertyTypeSectorModel,
    PropertyTypeSectorVersionModel,
)


class PostgresPropertyTypeSectorRepository:
    """Persistencia SQLAlchemy sincrona; a substituicao e uma unica transacao."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, property_type: PropertyType) -> PropertyTypeSectors:
        with self._session_factory() as session:
            return _read(session, property_type)

    def replace(
        self,
        property_type: PropertyType,
        sector_ids: tuple[str, ...],
        expected_version: int,
    ) -> PropertyTypeSectors:
        try:
            with self._session_factory.begin() as session:
                # A linha da versao fica bloqueada ate o fim da transacao: duas substituicoes
                # a partir da mesma versao nao passam juntas pela comparacao (ADR-017).
                version_row = session.get(
                    PropertyTypeSectorVersionModel,
                    property_type.value,
                    with_for_update=True,
                )
                if version_row is None:
                    version_row = PropertyTypeSectorVersionModel(
                        property_type=property_type.value, version=1
                    )
                    session.add(version_row)

                if version_row.version != expected_version:
                    raise PreconditionFailedError

                session.execute(
                    delete(PropertyTypeSectorModel).where(
                        PropertyTypeSectorModel.property_type == property_type.value
                    )
                )
                session.add_all(
                    PropertyTypeSectorModel(
                        property_type=property_type.value,
                        sector_id=sector_id,
                        position=position,
                    )
                    for position, sector_id in enumerate(sector_ids)
                )
                version_row.version = expected_version + 1
        except IntegrityError as exc:
            # Duas primeiras substituicoes simultaneas de um tipo sem linha de versao.
            raise PreconditionFailedError from exc

        return PropertyTypeSectors(
            property_type=property_type,
            sector_ids=sector_ids,
            version=expected_version + 1,
        )

    def types_of_sector(self, sector_id: str) -> tuple[PropertyType, ...]:
        with self._session_factory() as session:
            linked = set(
                session.scalars(
                    select(PropertyTypeSectorModel.property_type).where(
                        PropertyTypeSectorModel.sector_id == sector_id
                    )
                )
            )

        return tuple(property_type for property_type in PropertyType if property_type.value in linked)


def _read(session: Session, property_type: PropertyType) -> PropertyTypeSectors:
    version_row = session.get(PropertyTypeSectorVersionModel, property_type.value)
    sector_ids = tuple(
        session.scalars(
            select(PropertyTypeSectorModel.sector_id)
            .where(PropertyTypeSectorModel.property_type == property_type.value)
            .order_by(PropertyTypeSectorModel.position)
        )
    )

    return PropertyTypeSectors(
        property_type=property_type,
        sector_ids=sector_ids,
        version=version_row.version if version_row is not None else 1,
    )
