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

from sqlalchemy import (
    ColumnElement,
    Select,
    and_,
    case,
    func,
    or_,
    select,
    text,
    true,
    update,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, aliased

from chat_api.application.ports.repositories import (
    CurrentParticipation,
    ListedConversation,
    PropertyChannel,
)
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
    MessageModel,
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

    def list_user_participations(
        self, conversation_id: str, user_id: str
    ) -> list[Participation]:
        return self._participations(conversation_id, current_only=False, user_id=user_id)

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
    ) -> list[ListedConversation]:
        """Pagina da lista de conversas, da atividade mais recente (SPEC-026, D9).

        Entra uma linha por conversa em que o colaborador tem algum periodo: o vigente ou,
        sem ele, o ultimo encerrado (DEC-086 q1). A ordem e o cursor usam `activity_at`:
        a `last_activity_at` da conversa para quem participa; para quem nao participa
        mais, a data da ultima mensagem dentro dos periodos dele ou, sem nenhuma, o
        `left_at` do ultimo periodo. Nada posterior a saida muda a posicao.

        A conversa 1 pra 1 aparece para quem nao a criou so depois da primeira mensagem,
        com `last_message_at` preenchido (pesquisa R6 da SPEC-022). `after` e a posicao do
        ultimo item da pagina anterior: `(activity_at, id)`.
        """

        participant = ConversationParticipantModel
        conversation = ConversationModel
        # O periodo de cada conversa: o vigente (`left_at` nulo vem primeiro) ou o
        # ultimo encerrado.
        ranked = (
            select(
                participant.id.label("participation_id"),
                func.row_number()
                .over(
                    partition_by=participant.conversation_id,
                    order_by=(
                        participant.left_at.desc().nulls_first(),
                        participant.joined_at.desc(),
                        participant.id.desc(),
                    ),
                )
                .label("position"),
            )
            .where(participant.user_id == user_id)
            .subquery()
        )
        # Ultima mensagem dentro de cada periodo encerrado da pessoa, pelo indice
        # `(conversation_id, seq)`. So entra na conta de quem nao participa mais, em que
        # todo periodo tem `left_seq`; o periodo vigente (`left_seq` nulo) nunca casa.
        period = aliased(participant)
        last_in_period = (
            select(MessageModel.seq.label("seq"), MessageModel.created_at.label("created_at"))
            .where(
                MessageModel.conversation_id == period.conversation_id,
                MessageModel.seq > period.joined_seq,
                period.left_seq.is_not(None),
                MessageModel.seq <= period.left_seq,
            )
            .order_by(MessageModel.seq.desc())
            .limit(1)
            .lateral()
        )
        last_visible_at = (
            select(last_in_period.c.created_at)
            .select_from(period)
            .join(last_in_period, true())
            .where(period.conversation_id == conversation.id, period.user_id == user_id)
            .order_by(last_in_period.c.seq.desc())
            .limit(1)
            .scalar_subquery()
        )
        activity_at = case(
            (participant.left_at.is_(None), conversation.last_activity_at),
            else_=func.coalesce(last_visible_at, participant.left_at),
        )

        listed = (
            select(
                conversation.id.label("conversation_id"),
                participant.id.label("participation_id"),
                activity_at.label("activity_at"),
            )
            .join(participant, participant.conversation_id == conversation.id)
            .join(
                ranked,
                and_(ranked.c.participation_id == participant.id, ranked.c.position == 1),
            )
            .where(
                participant.user_id == user_id,
                or_(
                    conversation.type != ConversationType.DIRECT.value,
                    conversation.created_by == user_id,
                    conversation.last_message_at.is_not(None),
                ),
                # A conversa em Solicitacoes, em Arquivadas ou excluida nao entra na lista
                # principal (SPEC-023, R10).
                or_(
                    ConversationParticipantModel.request_status.is_(None),
                    ConversationParticipantModel.request_status
                    == RequestStatus.ACCEPTED.value,
                ),
            )
            .cte("listed")
        )
        statement = (
            select(conversation, participant, listed.c.activity_at)
            .join(listed, listed.c.conversation_id == conversation.id)
            .join(participant, participant.id == listed.c.participation_id)
        )
        if after is not None:
            after_at, after_id = after
            after_uuid = _parse_uuid(after_id)
            if after_uuid is None:
                return []
            statement = statement.where(
                or_(
                    listed.c.activity_at < after_at,
                    and_(
                        listed.c.activity_at == after_at,
                        listed.c.conversation_id < after_uuid,
                    ),
                )
            )
        rows = self._session.execute(
            statement.order_by(
                listed.c.activity_at.desc(), listed.c.conversation_id.desc()
            ).limit(limit)
        ).all()
        return [
            ListedConversation(
                conversation=_to_conversation(conversation_model),
                participation=_to_participation(participant_model),
                activity_at=row_activity_at,
            )
            for conversation_model, participant_model, row_activity_at in rows
        ]

    def _page(
        self, statement: Select, after: tuple[datetime, str] | None, limit: int | None
    ) -> list[CurrentParticipation]:
        """Pastas de Solicitacoes (SPEC-023): ordena da atividade mais recente e corta
        depois de `after`, se houver."""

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

    def user_participations_for(
        self, user_id: str, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]:
        """Todos os periodos de `user_id` em varias conversas, por conversa (SPEC-026)."""

        parsed = [value for value in (_parse_uuid(i) for i in conversation_ids) if value]
        result: dict[str, list[Participation]] = {str(value): [] for value in parsed}
        if not parsed:
            return result
        rows = self._session.execute(
            select(ConversationParticipantModel)
            .where(
                ConversationParticipantModel.conversation_id.in_(parsed),
                ConversationParticipantModel.user_id == user_id,
            )
            .order_by(ConversationParticipantModel.joined_at, ConversationParticipantModel.id)
        ).scalars()
        for model in rows:
            result[str(model.conversation_id)].append(_to_participation(model))
        return result

    def list_property_channels(self) -> list[PropertyChannel]:
        rows = self._session.execute(
            select(
                ConversationModel.id,
                ConversationModel.property_id,
                ConversationModel.property_inactivated_at,
            )
            .where(ConversationModel.channel_kind == ChannelKind.PROPERTY.value)
            .order_by(ConversationModel.id)
        ).all()
        return [
            PropertyChannel(
                conversation_id=str(row.id),
                property_id=row.property_id,
                inactivated=row.property_inactivated_at is not None,
            )
            for row in rows
        ]

    def mark_property_inactivated(self, conversation_id: str, at: datetime) -> bool:
        """`UPDATE ... WHERE property_inactivated_at IS NULL RETURNING` (SPEC-026, R4).

        Sob concorrencia, a segunda passagem espera a trava da linha, ve a coluna ja
        preenchida e nao grava: o aviso sai uma vez so.
        """

        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return False
        result = self._session.execute(
            update(ConversationModel)
            .where(
                ConversationModel.id == parsed,
                ConversationModel.channel_kind == ChannelKind.PROPERTY.value,
                ConversationModel.property_inactivated_at.is_(None),
            )
            .values(property_inactivated_at=at)
            .returning(ConversationModel.id)
            .execution_options(synchronize_session=False)
        )
        return result.first() is not None

    def clear_property_inactivated(self, conversation_id: str) -> bool:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return False
        result = self._session.execute(
            update(ConversationModel)
            .where(
                ConversationModel.id == parsed,
                ConversationModel.property_inactivated_at.is_not(None),
            )
            .values(property_inactivated_at=None)
            .returning(ConversationModel.id)
            .execution_options(synchronize_session=False)
        )
        return result.first() is not None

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
        # Chamado depois de `lock_conversation`: o `last_seq` lido aqui e o da ultima
        # mensagem anterior a entrada (SPEC-026, pesquisa R1).
        last_seq = (
            select(ConversationModel.last_seq)
            .where(ConversationModel.id == uuid.UUID(conversation_id))
            .scalar_subquery()
        )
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
                last_read_seq=last_seq,
                # Limite de entrada do periodo: so ve `seq > joined_seq` (SPEC-026, R1).
                joined_seq=last_seq,
                # SPEC-025 (T012): a entrega implicita tambem comeca na entrada.
                delivered_seq=last_seq,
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
                # Limite de saida, lido sob a trava da conversa: so ve `seq <= left_seq`
                # (SPEC-026, pesquisa R1).
                left_seq=select(ConversationModel.last_seq)
                .where(ConversationModel.id == uuid.UUID(conversation_id))
                .scalar_subquery(),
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

    def _participations(
        self, conversation_id: str, *, current_only: bool, user_id: str | None = None
    ) -> list[Participation]:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return []
        statement = select(ConversationParticipantModel).where(
            ConversationParticipantModel.conversation_id == parsed
        )
        if user_id is not None:
            statement = statement.where(ConversationParticipantModel.user_id == user_id)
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
        delivered_seq=model.delivered_seq,
        joined_seq=model.joined_seq,
        left_seq=model.left_seq,
        request_status=RequestStatus(model.request_status) if model.request_status else None,
        request_first_seq=model.request_first_seq,
        continuation_authorized_at=model.continuation_authorized_at,
    )
