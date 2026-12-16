"""Portas dos repositorios do Chat.

Os repositorios recebem a mesma sessao de banco, e quem orquestra (o caso de uso) abre e
fecha a transacao: a mudanca de participacao e o item do historico sao gravados juntos
(ADR-029). O historico nunca e alterado nem excluido.
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from chat_api.application.ports.link_preview import LinkPreviewRepository
from chat_api.application.ports.realtime import RealtimeNotifier
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ParticipantRole,
)
from chat_api.domain.history import HistoryEntry
from chat_api.domain.member import MemberState
from chat_api.domain.message import DeletionReason, Message, MessageKind
from chat_api.domain.participation import LeftReason, Participation
from chat_api.domain.realtime import IssuedTicket, TicketGrant
from chat_api.domain.saved_messages import PinDuration, ViewerMarks


@dataclass(frozen=True, slots=True)
class CurrentParticipation:
    """Participacao vigente de um colaborador, com a conversa a que pertence."""

    conversation: Conversation
    participation: Participation


class MemberRepository(Protocol):
    """Situacao e lotacao copiadas do Servico de Usuarios (`chat_members`)."""

    def get(self, user_id: str) -> MemberState | None: ...

    def lock(self, user_id: str) -> None:
        """Serializa as mudancas do colaborador ate o fim da transacao."""
        ...

    def save(self, user_id: str, state: MemberState, updated_at: datetime) -> None: ...

    def list_active_user_ids(self) -> list[str]: ...


class ConversationRepository(Protocol):
    """Conversas e periodos de participacao (`conversations` e `conversation_participants`)."""

    def get(self, conversation_id: str) -> Conversation | None: ...

    def get_general_channel(self) -> Conversation: ...

    def get_property_channel(self, property_id: str) -> Conversation | None: ...

    def get_or_create_property_channel(self, property_id: str, at: datetime) -> Conversation:
        """Cria o canal da propriedade na primeira vez, sem duplicar sob concorrencia."""
        ...

    def get_direct(self, key: str) -> Conversation | None: ...

    def create_direct(
        self, key: str, created_by: str, at: datetime
    ) -> tuple[Conversation, bool]:
        """Cria a conversa do par sem duplicar; devolve a conversa e se foi criada agora."""
        ...

    def create(self, shape: ConversationShape, created_by: str | None, at: datetime) -> Conversation:
        ...

    def list_participations(self, conversation_id: str) -> list[Participation]:
        """Todos os periodos da conversa, vigentes e encerrados."""
        ...

    def list_current_participations(self, conversation_id: str) -> list[Participation]: ...

    def get_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None: ...

    def list_current_for_user(self, user_id: str) -> list[CurrentParticipation]: ...

    def list_visible_page(
        self, user_id: str, after: tuple[datetime, str] | None, limit: int
    ) -> list[CurrentParticipation]: ...

    def current_participations_for(
        self, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]: ...

    def count_current(self, conversation_id: str) -> int: ...

    def get_current_owner(self, conversation_id: str) -> Participation | None:
        """Periodo vigente do dono do grupo ou do canal manual; None nos demais."""
        ...

    def lock_conversation(self, conversation_id: str) -> None:
        """Serializa as mudancas de participacao da conversa ate o fim da transacao."""
        ...

    def open_participation(self, conversation_id: str, participation: Participation) -> bool:
        """Abre o periodo; devolve False se o colaborador ja tinha um periodo vigente."""
        ...

    def close_participation(
        self,
        conversation_id: str,
        user_id: str,
        at: datetime,
        reason: LeftReason,
        removed_by: str | None = None,
    ) -> bool:
        """Encerra o periodo vigente; devolve False se nao havia um."""
        ...

    def update_current_participation(
        self,
        conversation_id: str,
        user_id: str,
        *,
        role: ParticipantRole | None = None,
        can_publish: bool | None = None,
    ) -> bool: ...


class HistoryRepository(Protocol):
    """Historico funcional da conversa (`conversation_history`), so inclusao e leitura."""

    def append(self, conversation_id: str, entry: HistoryEntry) -> str: ...

    def list_for_conversation(self, conversation_id: str) -> Sequence[HistoryEntry]: ...

    def list_page(
        self,
        conversation_id: str,
        periods: Sequence[tuple[datetime, datetime | None]],
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> Sequence[Any]:
        """Itens (`id` e `entry`) dentro dos periodos, do mais recente; `after` e o cursor."""
        ...


@dataclass(frozen=True, slots=True)
class MessagePage:
    """Mensagens em ordem crescente de `seq` e se ha mais alem delas."""

    items: tuple[Message, ...]
    has_more: bool


@dataclass(frozen=True, slots=True)
class ConversationMessageFacts:
    """Ultima mensagem visivel e indicacao de nao lida de uma conversa (pesquisa R9)."""

    last_message: Message | None
    has_unread: bool


class MessageRepository(Protocol):
    """Mensagens (`messages`) e o ultimo `seq` visto (`last_read_seq`) - SPEC-024."""

    def find_by_client_id(self, author_user_id: str, client_message_id: str) -> Message | None:
        ...

    def append(
        self,
        conversation_id: str,
        author_user_id: str,
        client_message_id: str,
        body: str | None,
        *,
        kind: MessageKind = MessageKind.TEXT,
    ) -> tuple[Message, bool]:
        """Grava a mensagem com o proximo `seq` da conversa e a data e hora do servidor.

        Trava a conversa, atualiza `last_seq`, `last_message_at` e `last_activity_at` na
        mesma transacao. Se o mesmo autor ja gravou o mesmo `clientMessageId`, inclusive
        numa transacao concorrente, nada e gravado: devolve a mensagem existente e False.
        """
        ...

    def get(self, message_id: str) -> Message | None: ...

    def list_page(
        self,
        conversation_id: str,
        *,
        since: datetime,
        after_seq: int | None,
        limit: int,
    ) -> MessagePage:
        """Mais recentes, ou as primeiras depois de `after_seq`, gravadas desde `since`."""
        ...

    def facts_for(
        self, user_id: str, periods: Sequence[tuple[str, datetime, int]]
    ) -> dict[str, ConversationMessageFacts]:
        """Por conversa `(id, joined_at, last_read_seq)` do periodo vigente de `user_id`."""
        ...

    def advance_read(self, conversation_id: str, user_id: str, last_read_seq: int) -> None:
        """Avanca o `last_read_seq` do periodo vigente, so para cima e ate o `last_seq`."""
        ...

    # SPEC-031 (T035): edicao da mensagem, na transacao do caso de uso.

    def database_now(self) -> datetime:
        """O instante do pedido pelo relogio do banco (`clock_timestamp()`), o mesmo que
        gravou `created_at`. Chamado na primeira instrucao da transacao (pesquisa R3)."""
        ...

    def lock_for_change(
        self, conversation_id: str, message_id: str, *, since: datetime
    ) -> Message | None:
        """A mensagem da conversa, gravada desde `since` (o `joined_at` do periodo vigente),
        com a linha travada (`FOR UPDATE`) ate o fim da transacao; `None` quando nao existe,
        e de outra conversa ou e anterior a entrada (HTTP 404 `MESSAGE_NOT_FOUND`)."""
        ...

    def save_edit(self, message_id: str, body: str, edited_at: datetime) -> None:
        """Grava o texto novo e `edited_at`. `seq`, `last_message_at` e `last_activity_at`
        nao mudam (pesquisa R5)."""
        ...

    # SPEC-031 (T055): exclusao logica, na transacao do caso de uso.

    def save_deletion(
        self,
        message_id: str,
        *,
        deleted_at: datetime,
        deleted_by_user_id: str,
        reason: DeletionReason,
    ) -> None:
        """Grava `deleted_at`, `deleted_by_user_id` e `deletion_reason`. `body` e as versoes
        ficam no banco ate o expurgo (ADR-059, item 5); `seq`, `last_message_at` e
        `last_activity_at` nao mudam (pesquisa R5)."""
        ...


class MessageVersionRepository(Protocol):
    """Versoes anteriores da mensagem editada (`message_versions`) - SPEC-031, T034.

    So inclusao: nenhum caso de uso le versoes, e nenhuma rota as devolve (ADR-059, item 6;
    pesquisa R5). O expurgo da SPEC-026 as apaga junto com a mensagem, pelo `ON DELETE
    CASCADE`, sem passar por aqui.
    """

    def append(
        self, message_id: str, body: str, *, replaced_at: datetime, edited_by_user_id: str
    ) -> None:
        """Grava o texto substituido com o proximo numero de versao da mensagem (1 para o
        texto original). Quem chama ja tem a linha da mensagem travada
        (`MessageRepository.lock_for_change`), entao as edicoes simultaneas numeram em
        ordem, sem repetir."""
        ...


class RealtimeRepository(Protocol):
    """Tickets da conexao em tempo real (`realtime_tickets`) e destinatarios - SPEC-024."""

    def save_ticket(self, ticket: IssuedTicket, user_id: str, session_id: str) -> None: ...

    def use_ticket(self, ticket_hash: str) -> TicketGrant | None:
        """Usa o ticket de forma atomica: so uma vez e dentro da validade."""
        ...

    def current_participants_among(
        self, conversation_id: str, user_ids: Sequence[str]
    ) -> set[str]:
        """Quem, entre `user_ids`, tem periodo vigente na conversa."""
        ...

    def delete_expired_tickets(self) -> int: ...

    def current_participants_joined_by(
        self, conversation_id: str, user_ids: Sequence[str], sent_at: datetime
    ) -> set[str]:
        """Quem, entre `user_ids`, tem periodo vigente iniciado ate `sent_at` (SPEC-031,
        R6): quem entrou depois do envio nao ve a mensagem (DEC-017 q3)."""
        ...


@dataclass(frozen=True, slots=True)
class Repositories:
    """Os repositorios de uma transacao."""

    members: MemberRepository
    conversations: ConversationRepository
    history: HistoryRepository
    messages: MessageRepository
    realtime: RealtimeRepository
    notifier: RealtimeNotifier
    # SPEC-034: fixadas, marcacoes pessoais e a mensagem que a pessoa pode ler.
    pinned_messages: PinnedMessageRepository
    saved_messages: SavedMessageRepository
    message_reader: MessageReader
    # SPEC-032: a ligacao da previa ao envio entra na transacao da mensagem (R9).
    link_previews: LinkPreviewRepository
    # SPEC-031 (T034): so inclusao.
    message_versions: MessageVersionRepository


class UnitOfWork(Protocol):
    """Abre uma transacao: tudo o que for gravado nela entra junto ou nada entra."""

    def __call__(self) -> AbstractContextManager[Repositories]: ...


# SPEC-034: mensagens fixadas, favoritas e categorias. As tabelas estao no modelo de dados
# da spec; as consultas que a SPEC-031 muda (exclusao) e a SPEC-026 troca (leitura por
# periodo) ficam atras destas portas.


@dataclass(frozen=True, slots=True)
class PinnedMessageRecord:
    """Fixacao vigente, com a mensagem atual (`pinned_messages` e `messages`)."""

    message: Message
    duration: PinDuration
    pinned_at: datetime
    expires_at: datetime | None
    pinned_by_user_id: str


class PinnedMessageRepository(Protocol):
    """Fixadas da conversa (`pinned_messages`). Vigente: `expires_at` nulo ou no futuro,
    pelo relogio do banco (pesquisa da SPEC-034, R3)."""

    def list_current(self, conversation_id: str) -> list[PinnedMessageRecord]:
        """Vigentes da conversa, de `pinned_at` mais recente para o mais antigo."""
        ...

    def get_current(self, conversation_id: str, message_id: str) -> PinnedMessageRecord | None:
        ...

    def delete_expired(self, conversation_id: str) -> int:
        """Apaga as vencidas da conversa; chamado sob a trava da conversa, ao fixar."""
        ...

    def count_current(self, conversation_id: str) -> int: ...

    def save(
        self,
        conversation_id: str,
        message_id: str,
        pinned_by_user_id: str,
        duration: PinDuration,
    ) -> PinnedMessageRecord:
        """Grava a fixacao ou troca o tempo da existente, contado da hora do banco."""
        ...

    def delete(self, conversation_id: str, message_id: str) -> bool:
        """Desafixa; devolve False se a mensagem nao estava fixada ou ja tinha vencido."""
        ...

    def current_viewers_among(
        self, conversation_id: str, user_ids: Sequence[str]
    ) -> dict[str, datetime]:
        """Quem, entre `user_ids`, participa hoje, com a entrada do periodo vigente."""
        ...


@dataclass(frozen=True, slots=True)
class MessageCategoryRecord:
    """Categoria pessoal, com quantas mensagens a usam (`MessageCategory`)."""

    id: str
    name: str
    messages_count: int
    created_at: datetime


@dataclass(frozen=True, slots=True)
class SavedMessagePageRecord:
    """Mensagens salvas, da mais recente para a mais antiga, e se ha mais alem delas."""

    items: tuple[Message, ...]
    has_more: bool


class MarksReader(Protocol):
    """Marcacoes pessoais de uma pessoa nas mensagens de uma pagina (`viewerMarks`)."""

    def marks_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, ViewerMarks]:
        """Por mensagem marcada; a mensagem sem marcacao fica fora do dicionario."""
        ...


class SavedMessageRepository(MarksReader, Protocol):
    """Favoritas, categorias e marcacoes de categoria, sempre de uma pessoa so
    (`favorite_messages`, `message_categories` e `message_category_marks`)."""

    def add_favorite(self, user_id: str, message: Message) -> None:
        """Favorita; repetir nao muda nada."""
        ...

    def remove_favorite(self, user_id: str, message_id: str) -> None: ...

    def list_favorites(
        self, user_id: str, after: tuple[datetime, str] | None, limit: int
    ) -> SavedMessagePageRecord:
        """`after` e o cursor `(messages.created_at, messages.id)` do ultimo item visto."""
        ...

    def count_favorites(self, user_id: str) -> int: ...

    def lock_owner(self, user_id: str) -> None:
        """Serializa as criacoes de categoria da pessoa ate o fim da transacao."""
        ...

    def list_categories(self, user_id: str) -> list[MessageCategoryRecord]:
        """Da mais antiga para a mais nova."""
        ...

    def get_category(self, user_id: str, category_id: str) -> MessageCategoryRecord | None:
        """A categoria da pessoa; a de outra pessoa responde como inexistente."""
        ...

    def count_categories(self, user_id: str) -> int: ...

    def create_category(
        self, user_id: str, name: str, name_key: str
    ) -> MessageCategoryRecord | None:
        """Cria a categoria; devolve None se a pessoa ja tem uma com a mesma chave."""
        ...

    def rename_category(
        self, user_id: str, category_id: str, name: str, name_key: str
    ) -> bool:
        """Renomeia; devolve False se outra categoria da pessoa ja tem a mesma chave."""
        ...

    def delete_category(self, user_id: str, category_id: str) -> bool: ...

    def owned_category_ids(self, user_id: str, category_ids: Sequence[str]) -> set[str]:
        """Quais dos identificadores sao categorias da pessoa."""
        ...

    def set_message_categories(
        self, user_id: str, message: Message, category_ids: Sequence[str]
    ) -> None:
        """Deixa a mensagem exatamente nas categorias pedidas, na mesma transacao."""
        ...

    def list_category_messages(
        self,
        user_id: str,
        category_id: str,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> SavedMessagePageRecord: ...

    def count_category_messages(self, user_id: str, category_id: str) -> int: ...

    def delete_marks_for_message(self, message_id: str) -> None:
        """Apaga a favorita e as marcacoes de categoria de todos na mensagem excluida
        (SPEC-031), na transacao da exclusao (SPEC-034, T068)."""
        ...


class MessageReader(Protocol):
    """A mensagem que a pessoa pode ler (pesquisa da SPEC-034, R8)."""

    def readable_message(
        self, conversation_id: str, message_id: str, user_id: str
    ) -> Message | None:
        """A mensagem da conversa, se a pessoa a le; senao, None.

        Ate o merge da SPEC-026, so o periodo vigente, com o filtro da SPEC-024; a SPEC-026
        troca pela leitura dos periodos dela.
        """
        ...
