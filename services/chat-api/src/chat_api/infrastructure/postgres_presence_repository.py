"""Repositorio PostgreSQL da presenca (SPEC-027; pesquisa R2 a R4; data-model.md).

A tabela e `UNLOGGED`: uma linha por conexao, com a validade dela. As horas vem do
`now()` do banco, para que as instancias nao dependam do relogio umas das outras. A
varredura usa `FOR UPDATE SKIP LOCKED`, para duas instancias nao apagarem a mesma linha.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import timedelta

from sqlalchemy import and_, delete, func, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.application.ports.presence import PresenceFacts
from chat_api.domain.member import MemberStatus
from chat_api.infrastructure.database.models import (
    ChatMemberModel,
    PresenceConnectionModel,
)


def _valid_until(seconds: float):
    return func.now() + literal(timedelta(seconds=seconds))


class PostgresPresenceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def open(
        self, connection_id: str, user_id: str, instance_id: str, ttl_seconds: float
    ) -> bool:
        # Trava as linhas validas do colaborador: duas aberturas simultaneas em instancias
        # diferentes nao acham, as duas, que ele estava ausente. Com a tabela vazia para
        # ele, a corrida so gera um aviso a mais, inofensivo (pesquisa R4).
        had_other = (
            self._session.execute(
                select(PresenceConnectionModel.connection_id)
                .where(
                    PresenceConnectionModel.user_id == user_id,
                    PresenceConnectionModel.expires_at > func.now(),
                    PresenceConnectionModel.connection_id != uuid.UUID(connection_id),
                )
                .limit(1)
                .with_for_update()
            ).first()
            is not None
        )
        self._upsert([(connection_id, user_id)], instance_id, ttl_seconds)
        return had_other

    def refresh_open(
        self,
        connections: Sequence[tuple[str, str]],
        instance_id: str,
        ttl_seconds: float,
    ) -> None:
        if connections:
            self._upsert(connections, instance_id, ttl_seconds)

    def start_grace(
        self, connection_id: str, user_id: str, instance_id: str, grace_seconds: float
    ) -> None:
        # Upsert, e nao so `UPDATE`: se o batimento leu a conexao antes do fechamento e
        # grava depois, ele encontra a linha fechada e nao a reabre (R3, `_upsert`).
        statement = insert(PresenceConnectionModel).values(
            connection_id=uuid.UUID(connection_id),
            user_id=user_id,
            instance_id=uuid.UUID(instance_id),
            is_open=False,
            expires_at=_valid_until(grace_seconds),
        )
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=[PresenceConnectionModel.connection_id],
                set_={"is_open": False, "expires_at": statement.excluded.expires_at},
                where=PresenceConnectionModel.is_open.is_(True),
            )
        )

    def start_grace_for_instance(self, instance_id: str, grace_seconds: float) -> None:
        self._session.execute(
            update(PresenceConnectionModel)
            .where(
                PresenceConnectionModel.instance_id == uuid.UUID(instance_id),
                PresenceConnectionModel.is_open.is_(True),
            )
            .values(is_open=False, expires_at=_valid_until(grace_seconds))
            .execution_options(synchronize_session=False)
        )

    def delete_user(self, user_id: str) -> None:
        self._session.execute(
            delete(PresenceConnectionModel)
            .where(PresenceConnectionModel.user_id == user_id)
            .execution_options(synchronize_session=False)
        )

    def sweep(self, limit: int) -> list[str]:
        expired = (
            select(PresenceConnectionModel.connection_id)
            .where(PresenceConnectionModel.expires_at <= func.now())
            .limit(limit)
            .with_for_update(skip_locked=True)
            .scalar_subquery()
        )
        removed = set(
            self._session.execute(
                delete(PresenceConnectionModel)
                .where(PresenceConnectionModel.connection_id.in_(expired))
                .returning(PresenceConnectionModel.user_id)
                .execution_options(synchronize_session=False)
            ).scalars()
        )
        if not removed:
            return []
        still_online = set(
            self._session.execute(
                select(PresenceConnectionModel.user_id)
                .where(
                    PresenceConnectionModel.user_id.in_(removed),
                    PresenceConnectionModel.expires_at > func.now(),
                )
                .distinct()
            ).scalars()
        )
        return sorted(removed - still_online)

    def facts(self, user_ids: Sequence[str]) -> dict[str, PresenceFacts]:
        unique = list(dict.fromkeys(user_ids))
        if not unique:
            return {}
        statuses = dict(
            self._session.execute(
                select(ChatMemberModel.user_id, ChatMemberModel.status).where(
                    ChatMemberModel.user_id.in_(unique)
                )
            ).all()
        )
        online = set(
            self._session.execute(
                select(PresenceConnectionModel.user_id)
                .where(
                    and_(
                        PresenceConnectionModel.user_id.in_(unique),
                        PresenceConnectionModel.expires_at > func.now(),
                    )
                )
                .distinct()
            ).scalars()
        )
        return {
            user_id: PresenceFacts(
                member_status=_member_status(statuses.get(user_id)),
                has_valid_connection=user_id in online,
            )
            for user_id in unique
        }

    def _upsert(
        self,
        connections: Sequence[tuple[str, str]],
        instance_id: str,
        ttl_seconds: float,
    ) -> None:
        statement = insert(PresenceConnectionModel).values(
            [
                {
                    "connection_id": uuid.UUID(connection_id),
                    "user_id": user_id,
                    "instance_id": uuid.UUID(instance_id),
                    "is_open": True,
                    "expires_at": _valid_until(ttl_seconds),
                }
                for connection_id, user_id in connections
            ]
        )
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=[PresenceConnectionModel.connection_id],
                set_={
                    "instance_id": statement.excluded.instance_id,
                    "is_open": True,
                    "expires_at": statement.excluded.expires_at,
                },
                # A linha ja em carencia nao volta a aberta pelo batimento (R3).
                where=PresenceConnectionModel.is_open.is_(True),
            )
        )


def _member_status(raw: object) -> MemberStatus | None:
    if raw is None:
        return None
    try:
        return MemberStatus(raw)
    except ValueError:
        return None
