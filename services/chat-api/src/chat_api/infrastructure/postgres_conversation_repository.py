"""Repositorio PostgreSQL de `conversations` e `conversation_participants`.

As unicidades (um canal geral, um canal por propriedade, uma conversa por par, um periodo
vigente por pessoa e um dono vigente por conversa) sao garantidas pelos indices unicos
parciais da migracao 0001. A criacao concorrente usa `INSERT ... ON CONFLICT DO NOTHING`
e le a linha que venceu.

O estado das Solicitacoes e a autorizacao de continuacao ficam no periodo de participacao
da conversa 1 pra 1 (SPEC-023, migracao chat003).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, Select, and_, func, or_, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import CurrentParticipation
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.conversation_request import RequestState, RequestStatus
from chat_api.domain.participation import LeftReason, Participation
from chat_api.infrastructure.database.models import (
    GENERAL_CHANNEL_ID,
    ConversationModel,
    ConversationParticipantModel,
)


class PostgresConversationRepository:
    """Le e grava conversas e periodos de participacao na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # Conversas

    def get(self, conversation_id: str) -> Conversation | None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return None
        model = self._session.get(ConversationModel, parsed)
        return _to_conversation(model) if model is not None else None

    def get_general_channel(self) -> Conversation:
        model = self._session.get(ConversationModel, GENERAL_CHANNEL_ID)
        if model is None:
            raise RuntimeError("O canal geral nao existe: rode as migracoes do chat-api.")
        return _to_conversation(model)

    def get_property_channel(self, property_id: str) -> Conversation | None:
        model = self._session.execute(
            select(ConversationModel).where(
                ConversationModel.channel_kind == ChannelKind.PROPERTY.value,
                ConversationModel.property_id == property_id,
            )
        ).scalar_one_or_none()
        return _to_conversation(model) if model is not None else None

    def get_or_create_property_channel(self, property_id: str, at: datetime) -> Conversation:
        self._session.execute(
            insert(ConversationModel)
            .values(
                id=uuid.uuid4(),
                type=ConversationType.CHANNEL.value,
                channel_kind=ChannelKind.PROPERTY.value,
                property_id=property_id,
                created_by=None,
                created_at=at,
                last_activity_at=at,
            )
            .on_conflict_do_nothing(
                index_elements=[ConversationModel.property_id],
                index_where=text("channel_kind = 'property'"),
            )
        )
        channel = self.get_property_channel(property_id)
        if channel is None:  # pragma: no cover - o indice unico garante a linha
            raise RuntimeError("Canal da propriedade nao encontrado depois da criacao.")
        return channel

    def get_direct(self, key: str) -> Conversation | None:
        model = self._session.execute(
            select(ConversationModel).where(
                ConversationModel.type == ConversationType.DIRECT.value,
                ConversationModel.direct_key == key,
            )
        ).scalar_one_or_none()
        return _to_conversation(model) if model is not None else None

    def create_direct(
        self, key: str, created_by: str, at: datetime
    ) -> tuple[Conversation, bool]:
        """Cria a conversa do par; sob concorrencia, devolve a que venceu (FR-002).

        Devolve a conversa e se ela foi criada agora.
        """

        created_id = self._session.execute(
            insert(ConversationModel)
            .values(
                id=uuid.uuid4(),
                type=ConversationType.DIRECT.value,
                direct_key=key,
                created_by=created_by,
                created_at=at,
                last_activity_at=at,
            )
            .on_conflict_do_nothing(
                index_elements=[ConversationModel.direct_key],
                index_where=text("type = 'direct'"),
            )
            .returning(ConversationModel.id)
        ).scalar_one_or_none()
        conversation = self.get_direct(key)
        if conversation is None:  # pragma: no cover - o indice unico garante a linha
            raise RuntimeError("Conversa 1 pra 1 nao encontrada depois da criacao.")
        return conversation, created_id is not None

    def create(
        self, shape: ConversationShape, created_by: str | None, at: datetime
    ) -> Conversation:
        model = ConversationModel(
            id=uuid.uuid4(),
            type=shape.type.value,
            channel_kind=shape.channel_kind.value if shape.channel_kind else None,
            property_id=shape.property_id,
            name=shape.name,
            direct_key=shape.direct_key,
            created_by=created_by,
            created_at=at,
            last_activity_at=at,
        )
        self._session.add(model)
        self._session.flush()
        return _to_conversation(model)

    # Participacoes

    def list_participations(self, conversation_id: str) -> list[Participation]:
        return self._participations(conversation_id, current_only=False)

    def list_current_participations(self, conversation_id: str) -> list[Participation]:
        return self._participations(conversation_id, current_only=True)

    def get_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return None
        model = self._session.execute(
            select(ConversationParticipantModel).where(
                ConversationParticipantModel.conversation_id == parsed,
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
            )
        ).scalar_one_or_none()
        return _to_participation(model) if model is not None else None

    def list_current_for_user(self, user_id: str) -> list[CurrentParticipation]:
        rows = self._session.execute(
            select(ConversationModel, ConversationParticipantModel)
            .join(
                ConversationParticipantModel,
                ConversationParticipantModel.conversation_id == ConversationModel.id,
            )
            .where(
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
            )
            .order_by(ConversationModel.last_activity_at.desc(), ConversationModel.id.desc())
        ).all()
        return [
            CurrentParticipation(
                conversation=_to_conversation(conversation),
                participation=_to_participation(participant),
            )
            for conversation, participant in rows
        ]

    def list_visible_page(
        self,
        user_id: str,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> list[CurrentParticipation]:
        """Pagina da lista de conversas: so os periodos vigentes, da atividade mais recente.

        A conversa 1 pra 1 aparece para quem nao a criou so depois da primeira mensagem,
        com `last_message_at` preenchido (pesquisa R6). `after` e a posicao do ultimo item
        da pagina anterior: `(last_activity_at, id)`.
        """

        statement = (
            select(ConversationModel, ConversationParticipantModel)
            .join(
                ConversationParticipantModel,
                ConversationParticipantModel.conversation_id == ConversationModel.id,
            )
            .where(
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
                or_(
                    ConversationModel.type != ConversationType.DIRECT.value,
                    ConversationModel.created_by == user_id,
                    ConversationModel.last_message_at.is_not(None),
                ),
                # A conversa em Solicitacoes, em Arquivadas ou excluida nao entra na lista
                # principal (SPEC-023, R10).
                or_(
                    ConversationParticipantModel.request_status.is_(None),
                    ConversationParticipantModel.request_status
                    == RequestStatus.ACCEPTED.value,
                ),
            )
        )
        return self._page(statement, after, limit)

    def _page(
        self, statement: Select, after: tuple[datetime, str] | None, limit: int | None
    ) -> list[CurrentParticipation]:
        """Ordena da atividade mais recente e corta depois de `after`, se houver."""

        if after is not None:
            condition = _after(after)
            if condition is None:
                return []
            statement = statement.where(condition)
        statement = statement.order_by(
            ConversationModel.last_activity_at.desc(), ConversationModel.id.desc()
        )
        if limit is not None:
            statement = statement.limit(limit)
        rows = self._session.execute(statement).all()
        return [
            CurrentParticipation(
                conversation=_to_conversation(conversation),
                participation=_to_participation(participant),
            )
            for conversation, participant in rows
        ]

    def current_participations_for(
        self, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]:
        """Periodos vigentes de varias conversas de uma vez, por conversa."""

        parsed = [value for value in (_parse_uuid(i) for i in conversation_ids) if value]
        result: dict[str, list[Participation]] = {str(value): [] for value in parsed}
        if not parsed:
            return result
        rows = self._session.execute(
            select(ConversationParticipantModel)
            .where(
                ConversationParticipantModel.conversation_id.in_(parsed),
                ConversationParticipantModel.left_at.is_(None),
            )
            .order_by(
                ConversationParticipantModel.joined_at, ConversationParticipantModel.user_id
            )
        ).scalars()
        for model in rows:
            result[str(model.conversation_id)].append(_to_participation(model))
        return result

    def count_current(self, conversation_id: str) -> int:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return 0
        return int(
            self._session.execute(
                select(func.count())
                .select_from(ConversationParticipantModel)
                .where(
                    ConversationParticipantModel.conversation_id == parsed,
                    ConversationParticipantModel.left_at.is_(None),
                )
            ).scalar_one()
        )

    def get_current_owner(self, conversation_id: str) -> Participation | None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return None
        model = (
            self._session.execute(
                select(ConversationParticipantModel).where(
                    ConversationParticipantModel.conversation_id == parsed,
                    ConversationParticipantModel.role == ParticipantRole.OWNER.value,
                    ConversationParticipantModel.left_at.is_(None),
                )
            )
            .scalars()
            .first()
        )
        return _to_participation(model) if model is not None else None

    def lock_conversation(self, conversation_id: str) -> None:
        """Serializa, ate o fim da transacao, as mudancas de participacao da conversa."""

        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"chat_conversation:{conversation_id}"},
        )

    def open_participation(self, conversation_id: str, participation: Participation) -> bool:
        result = self._session.execute(
            insert(ConversationParticipantModel)
            .values(
                id=uuid.uuid4(),
                conversation_id=uuid.UUID(conversation_id),
                user_id=participation.user_id,
                role=participation.role.value,
                can_publish=participation.can_publish,
                joined_at=participation.joined_at,
                # Quem entra so ve dali em diante (DEC-017 q3; SPEC-024, pesquisa R9): o
                # ultimo `seq` visto comeca no `last_seq` da conversa neste momento.
                last_read_seq=select(ConversationModel.last_seq)
                .where(ConversationModel.id == uuid.UUID(conversation_id))
                .scalar_subquery(),
                # Estado inicial da conversa 1 pra 1 (SPEC-023, R4); nulo nos demais.
                request_status=(
                    participation.request_status.value
                    if participation.request_status is not None
                    else None
                ),
                request_status_changed_at=(
                    participation.joined_at if participation.request_status is not None else None
                ),
                request_first_seq=participation.request_first_seq,
                continuation_authorized_at=participation.continuation_authorized_at,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    ConversationParticipantModel.conversation_id,
                    ConversationParticipantModel.user_id,
                ],
                index_where=text("left_at IS NULL"),
            )
            .returning(ConversationParticipantModel.id)
        )
        return result.first() is not None

    def close_participation(
        self,
        conversation_id: str,
        user_id: str,
        at: datetime,
        reason: LeftReason,
        removed_by: str | None = None,
    ) -> bool:
        current = self.get_current_participation(conversation_id, user_id)
        if current is None:
            return False
        closed = current.close(at, reason, removed_by)
        result = self._session.execute(
            update(ConversationParticipantModel)
            .where(
                ConversationParticipantModel.conversation_id == uuid.UUID(conversation_id),
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
            )
            .values(
                left_at=closed.left_at,
                left_reason=reason.value,
                removed_by=removed_by,
            )
        )
        return result.rowcount == 1

    def update_current_participation(
        self,
        conversation_id: str,
        user_id: str,
        *,
        role: ParticipantRole | None = None,
        can_publish: bool | None = None,
    ) -> bool:
        values: dict[str, object] = {}
        if role is not None:
            values["role"] = role.value
        if can_publish is not None:
            values["can_publish"] = can_publish
        if not values:
            return False
        result = self._session.execute(
            update(ConversationParticipantModel)
            .where(
                ConversationParticipantModel.conversation_id == uuid.UUID(conversation_id),
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
            )
            .values(**values)
        )
        return result.rowcount == 1

    # Solicitacoes e perfil restrito (SPEC-023)

    def lock_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return None
        model = self._session.execute(
            select(ConversationParticipantModel)
            .where(
                ConversationParticipantModel.conversation_id == parsed,
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
            )
            .with_for_update()
        ).scalar_one_or_none()
        return _to_participation(model) if model is not None else None

    def save_request_state(
        self, conversation_id: str, user_id: str, state: RequestState, at: datetime
    ) -> bool:
        result = self._session.execute(
            update(ConversationParticipantModel)
            .where(*_current(conversation_id, user_id))
            .values(
                request_status=state.status.value,
                request_status_changed_at=at,
                request_first_seq=state.first_seq,
            )
        )
        return result.rowcount == 1

    def authorize_continuation(self, conversation_id: str, user_id: str, at: datetime) -> bool:
        result = self._session.execute(
            update(ConversationParticipantModel)
            .where(
                *_current(conversation_id, user_id),
                ConversationParticipantModel.continuation_authorized_at.is_(None),
            )
            .values(continuation_authorized_at=at)
        )
        return result.rowcount == 1

    def list_request_page(
        self,
        user_id: str,
        status: RequestStatus,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> list[CurrentParticipation]:
        return self._page(self._request_folder(user_id, status), after, limit)

    def list_request_folder(
        self, user_id: str, status: RequestStatus
    ) -> list[CurrentParticipation]:
        return self._page(self._request_folder(user_id, status), None, None)

    def count_pending_requests(self, user_id: str) -> int:
        statement = self._request_folder(user_id, RequestStatus.PENDING)
        return int(
            self._session.execute(
                select(func.count()).select_from(statement.subquery())
            ).scalar_one()
        )

    def _request_folder(self, user_id: str, status: RequestStatus) -> Select:
        """Periodos vigentes de `user_id` em conversas 1 pra 1 com o estado `status`, so as
        que ja tem a primeira mensagem da solicitacao (modelo de dados,
        `ConversationRequest`). Usa o indice parcial `ix_participants_request_folder`."""

        return (
            select(ConversationModel, ConversationParticipantModel)
            .join(
                ConversationParticipantModel,
                ConversationParticipantModel.conversation_id == ConversationModel.id,
            )
            .where(
                ConversationParticipantModel.user_id == user_id,
                ConversationParticipantModel.left_at.is_(None),
                ConversationParticipantModel.request_status == status.value,
                ConversationParticipantModel.request_first_seq.is_not(None),
                ConversationModel.type == ConversationType.DIRECT.value,
                ConversationModel.last_message_at.is_not(None),
            )
        )

    def _participations(self, conversation_id: str, *, current_only: bool) -> list[Participation]:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return []
        statement = select(ConversationParticipantModel).where(
            ConversationParticipantModel.conversation_id == parsed
        )
        if current_only:
            statement = statement.where(ConversationParticipantModel.left_at.is_(None))
        statement = statement.order_by(
            ConversationParticipantModel.joined_at, ConversationParticipantModel.user_id
        )
        return [_to_participation(model) for model in self._session.execute(statement).scalars()]


def _current(conversation_id: str, user_id: str) -> tuple[ColumnElement[bool], ...]:
    """Condicao do periodo vigente de `user_id` na conversa."""

    return (
        ConversationParticipantModel.conversation_id == uuid.UUID(conversation_id),
        ConversationParticipantModel.user_id == user_id,
        ConversationParticipantModel.left_at.is_(None),
    )


def _after(after: tuple[datetime, str]) -> ColumnElement[bool] | None:
    """Itens depois do cursor `(last_activity_at, id)`; None com identificador invalido."""

    after_at, after_id = after
    after_uuid = _parse_uuid(after_id)
    if after_uuid is None:
        return None
    return or_(
        ConversationModel.last_activity_at < after_at,
        and_(
            ConversationModel.last_activity_at == after_at,
            ConversationModel.id < after_uuid,
        ),
    )


def _parse_uuid(value: str) -> uuid.UUID | None:
    """Identificador opaco que nao e UUID vira conversa inexistente, sem erro de banco."""

    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None


def _to_conversation(model: ConversationModel) -> Conversation:
    return Conversation(
        id=str(model.id),
        shape=ConversationShape(
            type=ConversationType(model.type),
            channel_kind=ChannelKind(model.channel_kind) if model.channel_kind else None,
            property_id=model.property_id,
            name=model.name,
            direct_key=model.direct_key,
        ),
        created_by=model.created_by,
        created_at=model.created_at,
        last_activity_at=model.last_activity_at,
        last_message_at=model.last_message_at,
        last_seq=model.last_seq,
    )


def _to_participation(model: ConversationParticipantModel) -> Participation:
    return Participation(
        user_id=model.user_id,
        role=ParticipantRole(model.role),
        can_publish=model.can_publish,
        joined_at=model.joined_at,
        left_at=model.left_at,
        left_reason=LeftReason(model.left_reason) if model.left_reason else None,
        removed_by=model.removed_by,
        last_read_seq=model.last_read_seq,
        request_status=RequestStatus(model.request_status) if model.request_status else None,
        request_first_seq=model.request_first_seq,
        continuation_authorized_at=model.continuation_authorized_at,
    )
