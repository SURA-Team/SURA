"""Repositorio PostgreSQL de `chat_members`."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.database.models import ChatMemberModel


class PostgresMemberRepository:
    """Le e grava a situacao e a lotacao do colaborador, na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, user_id: str) -> MemberState | None:
        model = self._session.get(ChatMemberModel, user_id)
        if model is None:
            return None
        return MemberState(
            status=MemberStatus(model.status),
            property_id=model.property_id,
            effective_at=model.effective_at,
        )

    def get_for_update(self, user_id: str) -> MemberState | None:
        """Le com trava da linha, para serializar avisos simultaneos do mesmo colaborador."""

        model = self._session.execute(
            select(ChatMemberModel)
            .where(ChatMemberModel.user_id == user_id)
            .with_for_update()
        ).scalar_one_or_none()
        if model is None:
            return None
        return MemberState(
            status=MemberStatus(model.status),
            property_id=model.property_id,
            effective_at=model.effective_at,
        )

    def save(self, user_id: str, state: MemberState, updated_at: datetime) -> None:
        statement = insert(ChatMemberModel).values(
            user_id=user_id,
            status=state.status.value,
            property_id=state.property_id,
            effective_at=state.effective_at,
            updated_at=updated_at,
        )
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=[ChatMemberModel.user_id],
                set_={
                    "status": statement.excluded.status,
                    "property_id": statement.excluded.property_id,
                    "effective_at": statement.excluded.effective_at,
                    "updated_at": statement.excluded.updated_at,
                },
            )
        )

    def list_active_user_ids(self) -> list[str]:
        return list(
            self._session.execute(
                select(ChatMemberModel.user_id)
                .where(ChatMemberModel.status == MemberStatus.ACTIVE.value)
                .order_by(ChatMemberModel.user_id)
            ).scalars()
        )
