"""Repositorio PostgreSQL dos responsaveis do setor na propriedade (SPEC-009, D1, D2 e D7).

As funcoes `write_sector_lists` e `end_sector_lists` recebem a sessao de quem chama, para
que o efeito da transferencia e da inativacao (D3), a inativacao da propriedade e a
retirada do setor do tipo (D7) gravem as listas na mesma transacao da operacao de origem.

A troca confere de novo, na propria transacao, a propriedade ativa e o setor no tipo, com
as linhas travadas: a inativacao e a retirada do setor do tipo esperam a troca terminar,
ou a troca as ve terminadas (revisao do QA no #145, item 3).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC

from sqlalchemy import ColumnElement, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import PreconditionFailedError, SectorNotFoundError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property import PropertyAlreadyInactiveError, PropertyStatus
from org_api.domain.property_sector_managers import (
    FIRST_VERSION,
    PropertySectorManagers,
    SectorManager,
    order_sector_managers,
    remove_user,
)
from org_api.infrastructure.database.models import (
    PropertyModel,
    PropertySectorManagerModel,
    PropertySectorManagerVersionModel,
    PropertyTypeSectorModel,
    PropertyTypeSectorVersionModel,
)
from org_api.infrastructure.repositories.integrity_errors import violates
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)

# Chave primaria da linha de versao do par, com o nome padrao do PostgreSQL.
_VERSION_KEY = "property_sector_manager_versions_pkey"
_VERSION_COLUMNS = (
    "property_sector_manager_versions.property_id, property_sector_manager_versions.sector_id"
)


class PostgresPropertySectorManagerRepository:
    """Persistencia SQLAlchemy sincrona; cada troca e uma unica transacao (research D2)."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, property_id: str, sector_id: str) -> PropertySectorManagers:
        with self._session_factory() as session:
            return _read(session, property_id, sector_id)

    def replace(
        self,
        property_id: str,
        sector_id: str,
        managers: Sequence[SectorManager],
        expected_version: int,
        history: HistoryWriter,
    ) -> PropertySectorManagers:
        updated = PropertySectorManagers(
            property_id, sector_id, order_sector_managers(managers), expected_version + 1
        )
        try:
            with self._session_factory.begin() as session:
                _ensure_still_open(session, property_id, sector_id)
                (previous,) = write_sector_lists(session, (updated,))
                PostgresHistoryRepository.append(
                    session, history(property_id, sector_id, previous, updated.managers)
                )
        except IntegrityError as exc:
            # Duas primeiras trocas simultaneas de um par sem linha de versao. Outra
            # violacao, como a do historico, segue como erro.
            if not violates(exc, _VERSION_KEY, _VERSION_COLUMNS):
                raise
            raise PreconditionFailedError from exc

        return updated

    def lists_of_user(self, user_id: str) -> tuple[PropertySectorManagers, ...]:
        with self._session_factory() as session:
            pairs = session.execute(
                select(PropertySectorManagerModel.property_id, PropertySectorManagerModel.sector_id)
                .where(PropertySectorManagerModel.user_id == user_id)
                .order_by(PropertySectorManagerModel.property_id, PropertySectorManagerModel.sector_id)
            ).all()

            return tuple(_read(session, property_id, sector_id) for property_id, sector_id in pairs)

    def lists_of_property(self, property_id: str) -> tuple[PropertySectorManagers, ...]:
        with self._session_factory() as session:
            sector_ids = session.scalars(
                select(PropertySectorManagerModel.sector_id)
                .where(PropertySectorManagerModel.property_id == property_id)
                .distinct()
                .order_by(PropertySectorManagerModel.sector_id)
            ).all()

            return tuple(_read(session, property_id, sector_id) for sector_id in sector_ids)


def write_sector_lists(
    session: Session, updated: Sequence[PropertySectorManagers]
) -> tuple[tuple[SectorManager, ...], ...]:
    """Grava cada lista, com a versao `updated.version`, na sessao de quem chama.

    A linha de versao fica bloqueada ate o fim da transacao, e a versao gravada precisa ser
    `updated.version - 1`; senao, PreconditionFailedError, e a transacao e desfeita. Devolve os
    responsaveis anteriores de cada lista, na ordem recebida, lidos com a linha bloqueada,
    para o historico de quem chama (SPEC-012, D3).
    """

    previous = []
    for item in updated:
        version_row = session.get(
            PropertySectorManagerVersionModel,
            (item.property_id, item.sector_id),
            with_for_update=True,
        )
        current_version = version_row.version if version_row is not None else FIRST_VERSION
        if current_version != item.version - 1:
            raise PreconditionFailedError
        if version_row is None:
            version_row = PropertySectorManagerVersionModel(
                property_id=item.property_id, sector_id=item.sector_id, version=item.version
            )
            session.add(version_row)
            session.flush()
        else:
            version_row.version = item.version
        previous.append(_read_managers(session, item.property_id, item.sector_id))

        session.execute(
            delete(PropertySectorManagerModel).where(
                PropertySectorManagerModel.property_id == item.property_id,
                PropertySectorManagerModel.sector_id == item.sector_id,
            )
        )
        session.add_all(
            PropertySectorManagerModel(
                property_id=item.property_id,
                sector_id=item.sector_id,
                user_id=manager.user_id,
                is_primary=manager.primary,
                position=manager.position,
                assigned_at=manager.assigned_at,
                assigned_by=manager.assigned_by,
            )
            for manager in item.managers
        )
        session.flush()

    return tuple(previous)


def end_sector_lists(
    session: Session,
    *,
    property_id: str | None = None,
    sector_ids: Sequence[str] = (),
    property_type: str | None = None,
) -> tuple[EndedSectorManagers, ...]:
    """Apaga os responsaveis dos pares escolhidos e sobe a versao de todos eles.

    `property_id` escolhe os setores de uma propriedade (inativacao, D7); `sector_ids` com
    `property_type`, os setores retirados de um tipo nas propriedades dele (D7). A versao
    sobe tambem na lista ja vazia, para a troca que leu a versao antes recusar com 412
    (revisao do QA no #145, item 3); so a lista que tinha responsaveis volta em `ended`.
    """

    condition = _pairs_condition(property_id, sector_ids, property_type)
    if condition is None:
        return ()

    pairs = session.execute(
        select(PropertySectorManagerVersionModel.property_id, PropertySectorManagerVersionModel.sector_id)
        .where(condition)
        .order_by(PropertySectorManagerVersionModel.property_id, PropertySectorManagerVersionModel.sector_id)
    ).all()

    ended = []
    for pair_property_id, pair_sector_id in pairs:
        version_row = session.get(
            PropertySectorManagerVersionModel,
            (pair_property_id, pair_sector_id),
            with_for_update=True,
        )
        if version_row is None:
            continue
        version_row.version += 1
        previous = _read_managers(session, pair_property_id, pair_sector_id)
        if not previous:
            continue
        session.execute(
            delete(PropertySectorManagerModel).where(
                PropertySectorManagerModel.property_id == pair_property_id,
                PropertySectorManagerModel.sector_id == pair_sector_id,
            )
        )
        ended.append(
            EndedSectorManagers(pair_property_id, pair_sector_id, previous, (), version_row.version)
        )
    session.flush()

    return tuple(ended)


def removal_of_user(
    lists: Sequence[PropertySectorManagers], user_id: str
) -> tuple[PropertySectorManagers, ...]:
    """As listas depois da saida do usuario, com a versao seguinte (D3), para
    `write_sector_lists`."""

    return tuple(
        PropertySectorManagers(
            item.property_id, item.sector_id, remove_user(item.managers, user_id), item.version + 1
        )
        for item in lists
    )


def _pairs_condition(
    property_id: str | None, sector_ids: Sequence[str], property_type: str | None
) -> ColumnElement[bool] | None:
    if property_id is not None:
        return PropertySectorManagerVersionModel.property_id == property_id
    if sector_ids and property_type is not None:
        # Os setores retirados nas propriedades do tipo, sem montar o produto dos pares
        # (revisao do QA no #145, item 4).
        return PropertySectorManagerVersionModel.sector_id.in_(sector_ids) & (
            PropertySectorManagerVersionModel.property_id.in_(
                select(PropertyModel.id).where(PropertyModel.type == property_type)
            )
        )

    return None


def _ensure_still_open(session: Session, property_id: str, sector_id: str) -> None:
    """Confere de novo, com as linhas travadas, a propriedade ativa e o setor no tipo dela.

    `FOR SHARE` na propriedade e na versao dos setores do tipo: a inativacao
    (`save_property`) e a troca dos setores do tipo travam essas linhas com `FOR UPDATE`
    antes de encerrar as listas. Quem chega depois espera o commit do outro e le o estado
    gravado. Sem a linha de versao, o tipo nunca recebeu setores.
    """

    prop = session.execute(
        select(PropertyModel.status, PropertyModel.type)
        .where(PropertyModel.id == property_id)
        .with_for_update(read=True)
    ).one_or_none()
    if prop is None:
        raise PreconditionFailedError
    if prop.status == PropertyStatus.INACTIVE.value:
        raise PropertyAlreadyInactiveError

    type_version = session.execute(
        select(PropertyTypeSectorVersionModel.property_type)
        .where(PropertyTypeSectorVersionModel.property_type == prop.type)
        .with_for_update(read=True)
    ).one_or_none()
    in_type = (
        type_version is not None
        and session.execute(
            select(PropertyTypeSectorModel.sector_id).where(
                PropertyTypeSectorModel.property_type == prop.type,
                PropertyTypeSectorModel.sector_id == sector_id,
            )
        ).first()
        is not None
    )
    if not in_type:
        raise SectorNotFoundError


def _read(session: Session, property_id: str, sector_id: str) -> PropertySectorManagers:
    version_row = session.get(PropertySectorManagerVersionModel, (property_id, sector_id))

    return PropertySectorManagers(
        property_id,
        sector_id,
        _read_managers(session, property_id, sector_id),
        version_row.version if version_row is not None else FIRST_VERSION,
    )


def _read_managers(session: Session, property_id: str, sector_id: str) -> tuple[SectorManager, ...]:
    rows = session.scalars(
        select(PropertySectorManagerModel).where(
            PropertySectorManagerModel.property_id == property_id,
            PropertySectorManagerModel.sector_id == sector_id,
        )
    ).all()

    return order_sector_managers(
        SectorManager(
            user_id=row.user_id,
            primary=row.is_primary,
            position=row.position,
            assigned_at=_aware(row.assigned_at),
            assigned_by=row.assigned_by,
        )
        for row in rows
    )


def _aware(moment):
    # O SQLite dos testes devolve a data sem fuso; o PostgreSQL, com.
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)
