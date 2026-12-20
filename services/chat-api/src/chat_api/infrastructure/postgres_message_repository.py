"""Repositorio PostgreSQL das mensagens (`messages`) - SPEC-024.

- Ordem: a gravacao trava a linha da conversa com `UPDATE conversations SET last_seq =
  last_seq + 1 ... RETURNING`, e a data e hora e o `clock_timestamp()` lido depois da
  trava. Envios na mesma conversa sao serializados; conversas diferentes nao disputam a
  trava (pesquisa R3).
- Uma gravacao por mensagem: o indice unico `(author_user_id, client_message_id)`. A
  mensagem ja gravada e procurada antes; se outra transacao gravar a mesma no meio do
  caminho, a violacao do indice desfaz so o ponto de salvamento, inclusive o `last_seq`
  avancado, e a gravada e devolvida (pesquisa R4).
- Leitura (SPEC-026, pesquisas R1 e R2): so as mensagens dentro das faixas de `seq` dos
  periodos da pessoa (`visible_ranges`), pelo indice `(conversation_id, seq)`.
- Expurgo (SPEC-026, pesquisa R7; ADR-059): o corte e lido no banco; cada lote escolhe as
  mais antigas antes do corte pelo indice `ix_messages_created_at`, com `FOR UPDATE SKIP
  LOCKED`, e as apaga com `DELETE` na mesma transacao.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import (
    ColumnElement,
    and_,
    delete,
    func,
    insert,
    or_,
    select,
    text,
    tuple_,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import (
    ConversationMessageFacts,
    ReadAdvance,
)
from chat_api.domain.message import DeletionReason, Message, MessageKind
from chat_api.domain.message_window import (
    MessageWindow,
    WindowMode,
    WindowQuery,
    assemble,
)
from chat_api.domain.participation import SeqRange
from chat_api.domain.reply import ThreadSummary
from chat_api.infrastructure.database.models import ConversationModel, MessageModel
from chat_api.infrastructure.postgres_attachment_repository import attachments_of

CLIENT_ID_UNIQUE_INDEX = "uq_messages_author_client_id"


class PostgresMessageRepository:
    """Le e grava mensagens na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_client_id(
        self, author_user_id: str, client_message_id: str
    ) -> Message | None:
        client_uuid = _parse_uuid(client_message_id)
        if client_uuid is None:
            return None
        model = self._session.execute(
            select(MessageModel).where(
                MessageModel.author_user_id == author_user_id,
                MessageModel.client_message_id == client_uuid,
            )
        ).scalar_one_or_none()
        return _to_message(model) if model is not None else None

    def append(
        self,
        conversation_id: str,
        author_user_id: str,
        client_message_id: str,
        body: str | None,
        *,
        kind: MessageKind = MessageKind.TEXT,
        mentions: tuple[dict[str, object], ...] | None = None,
        reply_to_message_id: str | None = None,
        thread_root_id: str | None = None,
        sticker_id: str | None = None,
        search_text: str | None = None,
        task_id: str | None = None,
        task_title: str | None = None,
        message_id: str | None = None,
    ) -> tuple[Message, bool]:
        existing = self.find_by_client_id(author_user_id, client_message_id)
        if existing is not None:
            return existing, False

        conversation_uuid = uuid.UUID(conversation_id)
        # SPEC-029 (A2): o id gerado antes, ja usado no vinculo dos anexos.
        new_id = uuid.UUID(message_id) if message_id is not None else uuid.uuid4()
        try:
            with self._session.begin_nested():
                seq = self._session.execute(
                    update(ConversationModel)
                    .where(ConversationModel.id == conversation_uuid)
                    .values(last_seq=ConversationModel.last_seq + 1)
                    .returning(ConversationModel.last_seq)
                    .execution_options(synchronize_session=False)
                ).scalar_one()
                created_at = self._session.execute(
                    insert(MessageModel)
                    .values(
                        id=new_id,
                        conversation_id=conversation_uuid,
                        seq=seq,
                        author_user_id=author_user_id,
                        client_message_id=uuid.UUID(client_message_id),
                        body=body,
                        kind=kind.value,
                        # SPEC-030 (T036): as mencoes ja conferidas, na ordem do texto.
                        mentions=list(mentions) if mentions is not None else None,
                        # SPEC-030 (T050): citacao e thread, ja conferidas pelo caso de uso.
                        reply_to_message_id=_uuid_or_none(reply_to_message_id),
                        thread_root_id=_uuid_or_none(thread_root_id),
                        # SPEC-030 (T061): o id ja conferido contra a lista fechada.
                        sticker_id=sticker_id,
                        # SPEC-033: o texto buscavel entra na mesma instrucao.
                        search_text=search_text,
                        # SPEC-030 (T076): a tarefa do aviso, com o titulo daquele momento.
                        task_id=task_id,
                        task_title=task_title,
                        # Lida depois da trava: a data e hora acompanha o `seq` (R3).
                        created_at=func.clock_timestamp(),
                    )
                    .returning(MessageModel.created_at)
                ).scalar_one()
                self._session.execute(
                    update(ConversationModel)
                    .where(ConversationModel.id == conversation_uuid)
                    .values(last_message_at=created_at, last_activity_at=created_at)
                    .execution_options(synchronize_session=False)
                )
        except IntegrityError as exc:
            if _constraint_name(exc) != CLIENT_ID_UNIQUE_INDEX:
                raise
            # Outra transacao gravou a mesma mensagem primeiro (toque duplo, nova tentativa).
            existing = self.find_by_client_id(author_user_id, client_message_id)
            if existing is None:  # pragma: no cover - o indice unico garante a linha
                raise
            return existing, False

        return (
            Message(
                id=str(new_id),
                conversation_id=conversation_id,
                seq=int(seq),
                author_user_id=author_user_id,
                client_message_id=client_message_id,
                body=body,
                created_at=created_at,
                kind=kind,
                mentions=mentions,
                reply_to_message_id=reply_to_message_id,
                thread_root_id=thread_root_id,
                sticker_id=sticker_id,
                task_id=task_id,
                task_title=task_title,
            ),
            True,
        )

    def get(self, message_id: str) -> Message | None:
        parsed = _parse_uuid(message_id)
        if parsed is None:
            return None
        model = self._session.get(MessageModel, parsed)
        return _to_message(model) if model is not None else None

    # --- SPEC-030 (T050 a T052): citacao e thread ---------------------------------------

    def get_many(self, message_ids: Sequence[str]) -> dict[str, Message]:
        parsed = [
            item for item in (_parse_uuid(value) for value in message_ids) if item
        ]
        if not parsed:
            return {}
        models = self._session.execute(
            select(MessageModel).where(MessageModel.id.in_(parsed))
        ).scalars()
        return {str(model.id): _to_message(model) for model in models}

    def thread_summaries(
        self, conversation_id: str, root_ids: Sequence[str], ranges: Sequence[SeqRange]
    ) -> dict[str, ThreadSummary]:
        conversation_uuid = _parse_uuid(conversation_id)
        roots = [item for item in (_parse_uuid(value) for value in root_ids) if item]
        if conversation_uuid is None or not roots or not ranges:
            return {}
        rows = self._session.execute(
            select(
                MessageModel.thread_root_id,
                func.count(),
                func.max(MessageModel.created_at),
            )
            .where(
                MessageModel.conversation_id == conversation_uuid,
                MessageModel.thread_root_id.in_(roots),
                MessageModel.deleted_at.is_(None),
                _within(ranges),
            )
            .group_by(MessageModel.thread_root_id)
        ).all()
        return {
            str(root): ThreadSummary(reply_count=int(count), last_reply_at=last)
            for root, count, last in rows
        }

    def thread_reply_author_ids(self, root_id: str) -> list[str]:
        parsed = _parse_uuid(root_id)
        if parsed is None:
            return []
        rows = self._session.execute(
            select(
                MessageModel.author_user_id, func.min(MessageModel.seq).label("first")
            )
            .where(MessageModel.thread_root_id == parsed)
            .group_by(MessageModel.author_user_id)
            .order_by("first")
        ).all()
        return [author for author, _ in rows]

    def list_thread(
        self,
        conversation_id: str,
        root_id: str,
        ranges: Sequence[SeqRange],
        after_seq: int,
        limit: int,
    ) -> tuple[list[Message], bool]:
        conversation_uuid = _parse_uuid(conversation_id)
        root_uuid = _parse_uuid(root_id)
        if conversation_uuid is None or root_uuid is None or not ranges:
            return [], False
        models = list(
            self._session.execute(
                select(MessageModel)
                .where(
                    MessageModel.conversation_id == conversation_uuid,
                    MessageModel.thread_root_id == root_uuid,
                    MessageModel.seq > after_seq,
                    _within(ranges),
                )
                .order_by(MessageModel.seq.asc())
                .limit(limit + 1)
            ).scalars()
        )
        return [_to_message(model) for model in models[:limit]], len(models) > limit

    def list_window(
        self,
        conversation_id: str,
        ranges: Sequence[SeqRange],
        mode: WindowMode,
        point: int | None,
        limit: int,
    ) -> MessageWindow[Message]:
        query = WindowQuery(mode, point, limit)
        parsed = _parse_uuid(conversation_id)
        if parsed is None or not ranges:
            return assemble(query, [], [])
        visible = select(MessageModel).where(
            MessageModel.conversation_id == parsed,
            _within(ranges),
            # SPEC-030 (N6 e N7): a resposta em thread fica fora da lista principal e sai
            # so em `listThreadMessages`.
            MessageModel.thread_root_id.is_(None),
        )
        split = query.split

        # Lado de antes: do corte para tras, uma linha a mais para saber se ha mais.
        before_statement = visible
        if split is not None:
            before_statement = before_statement.where(MessageModel.seq < split)
        before_rows = list(
            self._session.execute(
                before_statement.order_by(MessageModel.seq.desc()).limit(
                    query.before_limit + 1
                )
            ).scalars()
        )

        after_rows: list[MessageModel] = []
        if query.has_after_side and split is not None:
            after_rows = list(
                self._session.execute(
                    visible.where(MessageModel.seq >= split)
                    .order_by(MessageModel.seq.asc())
                    .limit(query.after_limit + 1)
                ).scalars()
            )

        return assemble(
            query,
            [_to_message(model) for model in before_rows],
            [_to_message(model) for model in after_rows],
        )

    def facts_for(
        self, user_id: str, periods: Sequence[tuple[str, Sequence[SeqRange], int]]
    ) -> dict[str, ConversationMessageFacts]:
        # Uma linha por faixa: (conversa, depois de, ate, ultimo visto).
        flat = [
            (parsed, seq_range.after_seq, seq_range.up_to_seq, last_read_seq)
            for conversation_id, ranges, last_read_seq in periods
            if (parsed := _parse_uuid(conversation_id)) is not None
            for seq_range in ranges
        ]
        if not flat:
            return {}
        rows = self._session.execute(
            text(
                """
                WITH v AS (
                    SELECT * FROM unnest(
                        CAST(:conversation_ids AS uuid[]),
                        CAST(:after_seqs AS bigint[]),
                        CAST(:up_to_seqs AS bigint[]),
                        CAST(:last_read_seqs AS bigint[])
                    ) AS v(conversation_id, after_seq, up_to_seq, last_read_seq)
                ),
                latest AS (
                    SELECT DISTINCT ON (v.conversation_id)
                           v.conversation_id,
                           m.id, m.seq, m.author_user_id, m.client_message_id, m.body,
                           m.created_at, m.kind,
                           m.deleted_at, m.deleted_by_user_id, m.deletion_reason
                    FROM v
                    LEFT JOIN LATERAL (
                        SELECT * FROM messages AS l
                        WHERE l.conversation_id = v.conversation_id
                          AND l.seq > v.after_seq
                          AND (v.up_to_seq IS NULL OR l.seq <= v.up_to_seq)
                          -- SPEC-030 (N7): a resposta em thread nao e a previa.
                          AND l.thread_root_id IS NULL
                        ORDER BY l.seq DESC
                        LIMIT 1
                    ) AS m ON TRUE
                    ORDER BY v.conversation_id, m.seq DESC NULLS LAST
                ),
                unread AS (
                    SELECT v.conversation_id,
                           bool_or(
                               v.up_to_seq IS NULL AND EXISTS (
                                   SELECT 1 FROM messages AS u
                                   WHERE u.conversation_id = v.conversation_id
                                     AND u.seq > GREATEST(v.after_seq, v.last_read_seq)
                                     AND u.author_user_id <> :user_id
                                     -- SPEC-030 (N7): nem conta como nao lida.
                                     AND u.thread_root_id IS NULL
                               )
                           ) AS has_unread
                    FROM v
                    GROUP BY v.conversation_id
                )
                SELECT latest.*, unread.has_unread,
                       -- SPEC-029: os anexos que quem le recebe; o reprovado, so o autor.
                       (
                           SELECT count(*) FROM message_attachments AS a
                           WHERE a.message_id = latest.id
                             AND (latest.author_user_id = :user_id OR a.status <> 'rejected')
                       ) AS attachment_count
                FROM latest JOIN unread USING (conversation_id)
                """
            ),
            {
                "user_id": user_id,
                "conversation_ids": [item[0] for item in flat],
                "after_seqs": [item[1] for item in flat],
                "up_to_seqs": [item[2] for item in flat],
                "last_read_seqs": [item[3] for item in flat],
            },
        ).all()
        facts: dict[str, ConversationMessageFacts] = {}
        for row in rows:
            conversation_id = str(row.conversation_id)
            last_message = (
                Message(
                    id=str(row.id),
                    conversation_id=conversation_id,
                    seq=int(row.seq),
                    author_user_id=row.author_user_id,
                    client_message_id=str(row.client_message_id),
                    body=row.body,
                    created_at=row.created_at,
                    kind=MessageKind(row.kind),
                    # SPEC-031 (T054): a previa da excluida sai sem o texto (T012).
                    deleted_at=row.deleted_at,
                    deleted_by_user_id=row.deleted_by_user_id,
                    deletion_reason=_deletion_reason(row.deletion_reason),
                )
                if row.id is not None
                else None
            )
            facts[conversation_id] = ConversationMessageFacts(
                last_message=last_message,
                has_unread=bool(row.has_unread),
                last_message_attachment_count=int(row.attachment_count or 0),
            )
        return facts

    def advance_read(
        self, conversation_id: str, user_id: str, last_read_seq: int
    ) -> ReadAdvance | None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return None
        # SPEC-025 (T011): a marca anterior e lida com a linha travada, para a leitura
        # gravar so o intervalo que esta chamada avancou.
        previous = self._session.execute(
            text(
                """
                SELECT id, last_read_seq FROM conversation_participants
                WHERE conversation_id = :conversation_id
                  AND user_id = :user_id
                  AND left_at IS NULL
                FOR UPDATE
                """
            ),
            {"conversation_id": parsed, "user_id": user_id},
        ).first()
        if previous is None:
            return None
        # So avanca (o valor menor nao muda nada) e nunca passa do `last_seq` (R9).
        current = self._session.execute(
            text(
                """
                UPDATE conversation_participants AS p
                SET last_read_seq = LEAST(GREATEST(p.last_read_seq, :last_read_seq), c.last_seq)
                FROM conversations AS c
                WHERE c.id = p.conversation_id
                  AND p.id = :participation_id
                RETURNING p.last_read_seq
                """
            ),
            {"participation_id": previous.id, "last_read_seq": last_read_seq},
        ).scalar_one()
        return ReadAdvance(previous=previous.last_read_seq, current=current)

    def retention_cutoff(self, retention_months: int) -> datetime:
        # Lido no banco, como a data e hora das mensagens (`clock_timestamp()` no envio).
        return self._session.execute(
            text("SELECT now() - make_interval(months => :months)"),
            {"months": retention_months},
        ).scalar_one()

    def lock_expired_batch(self, cutoff: datetime, limit: int) -> list[str]:
        rows = self._session.execute(
            select(MessageModel.id)
            .where(MessageModel.created_at < cutoff)
            .order_by(MessageModel.created_at)
            .limit(limit)
            # Duas execucoes ao mesmo tempo nao disputam as mesmas linhas (pesquisa R7).
            .with_for_update(skip_locked=True)
        ).scalars()
        return [str(message_id) for message_id in rows]

    def delete_messages(self, message_ids: Sequence[str]) -> int:
        parsed = [
            value for value in (_parse_uuid(item) for item in message_ids) if value
        ]
        if not parsed:
            return 0
        result = self._session.execute(
            delete(MessageModel)
            .where(MessageModel.id.in_(parsed))
            .execution_options(synchronize_session=False)
        )
        return int(result.rowcount or 0)

    def get_many_by_seq(
        self, keys: Sequence[tuple[str, int]]
    ) -> dict[tuple[str, int], Message]:
        parsed = [
            (conversation_uuid, seq)
            for conversation_uuid, seq in (
                (_parse_uuid(conversation_id), seq) for conversation_id, seq in keys
            )
            if conversation_uuid is not None
        ]
        if not parsed:
            return {}
        models = self._session.execute(
            select(MessageModel).where(
                tuple_(MessageModel.conversation_id, MessageModel.seq).in_(parsed)
            )
        ).scalars()
        return {
            (str(model.conversation_id), int(model.seq)): _to_message(model)
            for model in models
        }

    # --- SPEC-031 (T035): edicao -------------------------------------------------------

    def database_now(self) -> datetime:
        # `clock_timestamp()`, e nao `now()`: o instante em que o pedido chega a esta
        # instrucao, pelo mesmo relogio que gravou `created_at` (pesquisa R3).
        return self._session.execute(select(func.clock_timestamp())).scalar_one()

    def lock_for_change(
        self, conversation_id: str, message_id: str, *, since: datetime
    ) -> Message | None:
        conversation_uuid = _parse_uuid(conversation_id)
        message_uuid = _parse_uuid(message_id)
        if conversation_uuid is None or message_uuid is None:
            return None
        # A trava da linha serializa edicoes e exclusoes da mesma mensagem: a segunda
        # espera o commit da primeira e le o texto e a exclusao que ela gravou (R5).
        model = self._session.execute(
            select(MessageModel)
            .where(
                MessageModel.id == message_uuid,
                MessageModel.conversation_id == conversation_uuid,
                # So as do periodo vigente de quem pede (DEC-017 q3).
                MessageModel.created_at >= since,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        return _to_message(model) if model is not None else None

    def save_edit(
        self,
        message_id: str,
        body: str,
        edited_at: datetime,
        mentions: tuple[dict[str, object], ...] | None = None,
        *,
        search_text: str | None = None,
    ) -> None:
        # So o texto, as mencoes do texto novo (SPEC-030, T036) e `edited_at` (T033):
        # `seq` e as datas da conversa nao mudam (R5). SPEC-033: `search_text` sempre
        # regravado, para o texto anterior sair do indice.
        self._session.execute(
            update(MessageModel)
            .where(MessageModel.id == uuid.UUID(message_id))
            .values(
                body=body,
                edited_at=edited_at,
                mentions=list(mentions) if mentions is not None else None,
                search_text=search_text,
            )
            .execution_options(synchronize_session=False)
        )

    # --- SPEC-031 (T055): exclusao logica ------------------------------------------------

    def save_deletion(
        self,
        message_id: str,
        *,
        deleted_at: datetime,
        deleted_by_user_id: str,
        reason: DeletionReason,
    ) -> None:
        # Exclusao logica: `body` e as versoes continuam gravados ate o expurgo (ADR-059,
        # item 5), e nenhuma leitura publica os devolve (a montagem usa a lista fechada).
        # `seq` e as datas da conversa nao mudam (R5).
        self._session.execute(
            update(MessageModel)
            .where(MessageModel.id == uuid.UUID(message_id))
            .values(
                deleted_at=deleted_at,
                deleted_by_user_id=deleted_by_user_id,
                deletion_reason=reason.value,
            )
            .execution_options(synchronize_session=False)
        )


def _within(ranges: Sequence[SeqRange]) -> ColumnElement[bool]:
    """`seq` dentro de pelo menos uma das faixas visiveis."""

    conditions = [
        MessageModel.seq > seq_range.after_seq
        if seq_range.up_to_seq is None
        else and_(
            MessageModel.seq > seq_range.after_seq,
            MessageModel.seq <= seq_range.up_to_seq,
        )
        for seq_range in ranges
    ]
    return or_(*conditions)


def _constraint_name(exc: IntegrityError) -> str | None:
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None


def _to_message(model: MessageModel) -> Message:
    return Message(
        id=str(model.id),
        conversation_id=str(model.conversation_id),
        seq=int(model.seq),
        author_user_id=model.author_user_id,
        client_message_id=str(model.client_message_id),
        body=model.body,
        created_at=model.created_at,
        kind=MessageKind(model.kind),
        edited_at=model.edited_at,
        # SPEC-031 (T054): a exclusao lida do banco.
        deleted_at=model.deleted_at,
        deleted_by_user_id=model.deleted_by_user_id,
        deletion_reason=_deletion_reason(model.deletion_reason),
        **message_extra_fields(model),
    )


def message_extra_fields(model: MessageModel) -> dict[str, object]:
    """Colunas da SPEC-030 (modelo de dados, "Colunas novas em `messages`") e os anexos
    da SPEC-029."""

    return {
        "mentions": tuple(model.mentions) if model.mentions is not None else None,
        "reply_to_message_id": _optional_str(model.reply_to_message_id),
        "thread_root_id": _optional_str(model.thread_root_id),
        "sticker_id": model.sticker_id,
        "task_id": model.task_id,
        "task_title": model.task_title,
        # SPEC-029: os anexos, pela relacao `selectin` do modelo.
        "attachments": attachments_of(model),
    }


def _uuid_or_none(value: str | None) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


def _optional_str(value: uuid.UUID | None) -> str | None:
    return str(value) if value is not None else None


def _deletion_reason(value: str | None) -> DeletionReason | None:
    return DeletionReason(value) if value is not None else None
