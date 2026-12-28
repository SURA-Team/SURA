"""Consultas da busca no historico (SPEC-033, T018, T029 e T038; pesquisa R1, R3, R4 e R5).

O alcance e a mesma regra da leitura da conversa (`visible_ranges`, SPEC-026), em SQL, por
juncao com os periodos da propria pessoa: `seq > joined_seq AND (left_seq IS NULL OR seq
<= left_seq)` (ADR-042, item 6; DEC-017 q2). Os periodos de uma pessoa nao se sobrepoem,
entao a juncao nao repete mensagem. A conversa que a pessoa excluiu de Solicitacoes fica
de fora (DEC-015 q3); a pendente e a arquivada entram, com o estado.

O texto usa o indice GIN parcial `ix_messages_search_text`: a consulta repete a expressao
(`to_tsvector('simple'::regconfig, search_text)`) e a condicao do indice (`deleted_at IS
NULL AND search_text IS NOT NULL`) para o planejador escolhe-lo. O texto buscado vai por
parametro.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Select,
    and_,
    exists,
    func,
    literal_column,
    or_,
    select,
    text,
    tuple_,
)
from sqlalchemy.orm import Session, aliased

from chat_api.application.ports.repositories import (
    MessageSearchFilters,
    MessageSearchHit,
    MessageSearchPageRecord,
)
from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.message_search import SearchText
from chat_api.infrastructure.database.models import (
    ConversationParticipantModel,
    MessageCategoryMarkModel,
    MessageModel,
)
from chat_api.infrastructure.postgres_message_repository import _to_message

# Os estados de Solicitacoes que entram na busca marcados (cenario 2.5).
_UNACCEPTED = frozenset({RequestStatus.PENDING.value, RequestStatus.ARCHIVED.value})
# Periodo vigente nao tem fim: compara como o maior `bigint`.
_NO_END = text("9223372036854775807")


class PostgresMessageSearchRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search(
        self,
        user_id: str,
        search: SearchText | None,
        filters: MessageSearchFilters,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> MessageSearchPageRecord:
        participant = ConversationParticipantModel
        statement = (
            select(MessageModel, participant.request_status)
            .join(
                participant,
                and_(
                    participant.conversation_id == MessageModel.conversation_id,
                    participant.user_id == user_id,
                    MessageModel.seq > participant.joined_seq,
                    or_(participant.left_seq.is_(None), MessageModel.seq <= participant.left_seq),
                ),
            )
            .where(
                # A mesma condicao do indice parcial: sem a excluida e sem a mensagem sem
                # texto (cenario 2.3; data-model.md).
                MessageModel.deleted_at.is_(None),
                MessageModel.search_text.is_not(None),
                or_(
                    participant.request_status.is_(None),
                    participant.request_status != RequestStatus.DELETED.value,
                ),
            )
        )
        if search is not None:
            # Todas as palavras pelo indice GIN, que responde sem reler o texto; a ordem
            # (frase) e conferida depois, abaixo.
            statement = statement.where(
                _matches(MessageModel.search_text, search.all_words_query)
            )
        if filters.sender_id is not None:
            statement = statement.where(MessageModel.author_user_id == filters.sender_id)
        if filters.created_from is not None:
            statement = statement.where(MessageModel.created_at >= filters.created_from)
        if filters.created_to is not None:
            statement = statement.where(MessageModel.created_at < filters.created_to)
        if filters.conversation_id is not None:
            conversation_uuid = _parse_uuid(filters.conversation_id)
            if conversation_uuid is None:
                # Nem conversa pode ser: a mesma pagina vazia da conversa alheia (N3).
                return MessageSearchPageRecord(items=(), has_more=False)
            statement = statement.where(MessageModel.conversation_id == conversation_uuid)
        if filters.category_id is not None:
            category_uuid = _parse_uuid(filters.category_id)
            if category_uuid is None:
                return MessageSearchPageRecord(items=(), has_more=False)
            statement = statement.where(
                exists().where(
                    MessageCategoryMarkModel.owner_user_id == user_id,
                    MessageCategoryMarkModel.category_id == category_uuid,
                    MessageCategoryMarkModel.message_id == MessageModel.id,
                )
            )
        if after is not None:
            after_at, after_id = after
            statement = statement.where(
                tuple_(MessageModel.created_at, MessageModel.id)
                < tuple_(after_at, uuid.UUID(after_id))
            )

        if search is None:
            # So filtros: o indice de `created_at` da a ordem.
            ordered = statement.order_by(MessageModel.created_at.desc(), MessageModel.id.desc())
            rows = self._session.execute(ordered.limit(limit + 1)).all()
        else:
            rows = self._session.execute(self._text_page(statement, search, limit)).all()
        items = tuple(
            MessageSearchHit(
                message=_to_message(model),
                request_status=status if status in _UNACCEPTED else None,
            )
            for model, status in rows[:limit]
        )
        return MessageSearchPageRecord(items=items, has_more=len(rows) > limit)

    @staticmethod
    def _text_page(statement: Select, search: SearchText, limit: int) -> Select:
        """A pagina da busca com texto (pesquisa R7, medida na T015).

        - A ordem usa `created_at + interval '0'`: o mesmo valor, mas o planejador deixa de
          percorrer o indice de `created_at` calculando `to_tsvector` linha a linha, o que
          fazia a palavra rara ler a tabela inteira; os candidatos vem do indice GIN.
        - Com mais de uma palavra, a frase (`<->`) precisa reler o texto de cada
          candidato. Os candidatos ja ordenados ficam numa subconsulta (`OFFSET 0` impede
          o PostgreSQL de junta-la a de fora), e a frase e conferida so ate a pagina
          encher: o `LIMIT` de fora para a leitura assim que acha `limit + 1`. A ordem da
          subconsulta e mantida pela leitura de fora, sem nova ordenacao.
        """

        ordered = statement.order_by(
            (MessageModel.created_at + text("interval '0'")).desc(), MessageModel.id.desc()
        )
        if not search.is_phrase:
            return ordered.limit(limit + 1)
        candidates = ordered.offset(0).subquery("candidates")
        message = aliased(MessageModel, candidates)
        return (
            select(message, candidates.c.request_status)
            .where(_matches(candidates.c.search_text, search.ts_query))
            .limit(limit + 1)
        )

    def people_ids(self, user_id: str) -> list[str]:
        viewer = aliased(ConversationParticipantModel)
        other = aliased(ConversationParticipantModel)
        rows = self._session.execute(
            select(other.user_id)
            .distinct()
            .join(viewer, viewer.conversation_id == other.conversation_id)
            .where(
                viewer.user_id == user_id,
                or_(
                    viewer.request_status.is_(None),
                    viewer.request_status != RequestStatus.DELETED.value,
                ),
                # Os dois periodos tem ao menos um `seq` em comum, ou estao juntos na
                # conversa agora: o maior inicio vem antes do menor fim (R5).
                func.greatest(viewer.joined_seq, other.joined_seq)
                < func.least(
                    func.coalesce(viewer.left_seq, _NO_END),
                    func.coalesce(other.left_seq, _NO_END),
                ),
            )
        ).scalars()
        return list(rows)


def _matches(search_text: Any, ts_query: str) -> Any:
    """`to_tsvector('simple'::regconfig, search_text) @@ to_tsquery('simple'::regconfig,
    :consulta)`: a mesma expressao do indice, com o texto por parametro."""

    simple = literal_column("'simple'::regconfig")
    return func.to_tsvector(simple, search_text).op("@@")(func.to_tsquery(simple, ts_query))


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except ValueError:
        return None
