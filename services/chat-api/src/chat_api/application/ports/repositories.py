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
from enum import StrEnum
from typing import Any, Protocol

from chat_api.application.ports.link_preview import LinkPreviewRepository
from chat_api.application.ports.notifications import NotificationOutboxWriter
from chat_api.application.ports.presence import PresenceRepository
from chat_api.application.ports.realtime import RealtimeNotifier
from chat_api.domain.attachment import (
    Attachment,
    AttachmentStatus,
    AttachmentType,
    NewAttachment,
)
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ParticipantRole,
)
from chat_api.domain.conversation_request import RequestState, RequestStatus
from chat_api.domain.history import HistoryEntry
from chat_api.domain.member import MemberState
from chat_api.domain.message import DeletionReason, Message, MessageKind
from chat_api.domain.message_search import SearchText
from chat_api.domain.message_window import MessageWindow, WindowMode
from chat_api.domain.mute import ConversationMute, MuteDuration
from chat_api.domain.notification_rules import RecipientFacts
from chat_api.domain.participation import LeftReason, Participation, SeqRange
from chat_api.domain.reaction import ReactionCount, ReactionRow
from chat_api.domain.realtime import IssuedTicket, TicketGrant
from chat_api.domain.receipts import ParticipationPeriod, Receipt
from chat_api.domain.reply import ThreadSummary
from chat_api.domain.saved_messages import PinDuration, ViewerMarks


@dataclass(frozen=True, slots=True)
class CurrentParticipation:
    """Participacao vigente de um colaborador, com a conversa a que pertence."""

    conversation: Conversation
    participation: Participation


@dataclass(frozen=True, slots=True)
class ListedConversation:
    """Item da lista de conversas (SPEC-026, DEC-086 q1 e D9 do plano).

    `participation` e o periodo vigente ou, sem ele, o ultimo periodo encerrado.
    `activity_at` e o valor da ordem e do cursor: a `last_activity_at` da conversa para
    quem participa; para quem nao participa mais, a data da ultima mensagem visivel ou,
    sem ela, o `left_at` do ultimo periodo.
    """

    conversation: Conversation
    participation: Participation
    activity_at: datetime


@dataclass(frozen=True, slots=True)
class PropertyChannel:
    """Canal de propriedade e se o aviso de inativacao esta marcado (SPEC-026, R4)."""

    conversation_id: str
    property_id: str
    inactivated: bool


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

    def get_or_create_property_channel(
        self, property_id: str, at: datetime
    ) -> Conversation:
        """Cria o canal da propriedade na primeira vez, sem duplicar sob concorrencia."""
        ...

    def get_direct(self, key: str) -> Conversation | None: ...

    def create_direct(
        self, key: str, created_by: str, at: datetime
    ) -> tuple[Conversation, bool]:
        """Cria a conversa do par sem duplicar; devolve a conversa e se foi criada agora."""
        ...

    def create(
        self, shape: ConversationShape, created_by: str | None, at: datetime
    ) -> Conversation: ...

    def list_participations(self, conversation_id: str) -> list[Participation]:
        """Todos os periodos da conversa, vigentes e encerrados."""
        ...

    def list_current_participations(
        self, conversation_id: str
    ) -> list[Participation]: ...

    def list_user_participations(
        self, conversation_id: str, user_id: str
    ) -> list[Participation]:
        """Todos os periodos de `user_id` na conversa, vigente e encerrados (SPEC-026)."""
        ...

    def get_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None: ...

    def list_current_for_user(self, user_id: str) -> list[CurrentParticipation]: ...

    def list_visible_page(
        self, user_id: str, after: tuple[datetime, str] | None, limit: int
    ) -> list[ListedConversation]:
        """Conversas com periodo vigente e, pela DEC-086 q1, as de ultimo periodo
        encerrado, por `(activity_at, id)` decrescente; `after` e o cursor (D9)."""
        ...

    def current_participations_for(
        self, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]: ...

    def user_participations_for(
        self, user_id: str, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]:
        """Todos os periodos de `user_id` em varias conversas, por conversa (SPEC-026)."""
        ...

    def list_property_channels(self) -> list[PropertyChannel]:
        """Todos os canais de propriedade, para o passo da reconciliacao (SPEC-026, R4)."""
        ...

    def mark_property_inactivated(self, conversation_id: str, at: datetime) -> bool:
        """Grava `property_inactivated_at` se ainda nao estiver gravada; devolve se gravou."""
        ...

    def clear_property_inactivated(self, conversation_id: str) -> bool:
        """Limpa `property_inactivated_at`; devolve se havia valor."""
        ...

    def count_current(self, conversation_id: str) -> int: ...

    def get_current_owner(self, conversation_id: str) -> Participation | None:
        """Periodo vigente do dono do grupo ou do canal manual; None nos demais."""
        ...

    def lock_conversation(self, conversation_id: str) -> None:
        """Serializa as mudancas de participacao da conversa ate o fim da transacao."""
        ...

    def open_participation(
        self, conversation_id: str, participation: Participation
    ) -> bool:
        """Abre o periodo; devolve False se o colaborador ja tinha um periodo vigente.

        Grava `joined_seq` com o `last_seq` da conversa: exige `lock_conversation` antes,
        na mesma transacao (SPEC-026, pesquisa R1).
        """
        ...

    def close_participation(
        self,
        conversation_id: str,
        user_id: str,
        at: datetime,
        reason: LeftReason,
        removed_by: str | None = None,
    ) -> bool:
        """Encerra o periodo vigente; devolve False se nao havia um.

        Grava `left_seq` com o `last_seq` da conversa: exige `lock_conversation` antes,
        na mesma transacao (SPEC-026, pesquisa R1).
        """
        ...

    def update_current_participation(
        self,
        conversation_id: str,
        user_id: str,
        *,
        role: ParticipantRole | None = None,
        can_publish: bool | None = None,
    ) -> bool: ...

    # Solicitacoes e perfil restrito (SPEC-023).

    def lock_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None:
        """Le o periodo vigente com trava da linha ate o fim da transacao (acoes de R5)."""
        ...

    def save_request_state(
        self, conversation_id: str, user_id: str, state: RequestState, at: datetime
    ) -> bool:
        """Grava `request_status`, `request_status_changed_at` e `request_first_seq` do
        periodo vigente; devolve False se nao havia um."""
        ...

    def authorize_continuation(
        self, conversation_id: str, user_id: str, at: datetime
    ) -> bool:
        """Preenche `continuation_authorized_at` do periodo vigente, se ainda vazio.

        Devolve True so quando preencheu agora; uma vez preenchida, nao muda (R8).
        """
        ...

    def list_request_page(
        self,
        user_id: str,
        status: RequestStatus,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> list[CurrentParticipation]:
        """Pagina de Solicitacoes (`pending`) ou Arquivadas (`archived`), da atividade mais
        recente, so com `last_message_at` e `request_first_seq` preenchidos. `after` e
        `(last_activity_at, id)` do ultimo item da pagina anterior."""
        ...

    def list_request_folder(
        self, user_id: str, status: RequestStatus
    ) -> list[CurrentParticipation]:
        """A pasta inteira, na mesma ordem, para a busca e o filtro (R10)."""
        ...

    def count_pending_requests(self, user_id: str) -> int:
        """`pendingCount`: solicitacoes `pending` ja visiveis (com mensagem)."""
        ...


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
class ConversationMessageFacts:
    """Ultima mensagem visivel e indicacao de nao lida de uma conversa (pesquisa R9)."""

    last_message: Message | None
    has_unread: bool
    # SPEC-029: anexos da ultima mensagem que quem le recebe (o reprovado so conta
    # para o autor), para o `attachmentCount` da previa.
    last_message_attachment_count: int = 0


@dataclass(frozen=True, slots=True)
class ReadAdvance:
    """O `last_read_seq` do periodo antes e depois de `advance_read` (SPEC-025, T011)."""

    previous: int
    current: int

    @property
    def advanced(self) -> bool:
        return self.current > self.previous


class MessageRepository(Protocol):
    """Mensagens (`messages`) e o ultimo `seq` visto (`last_read_seq`) - SPEC-024."""

    def find_by_client_id(
        self, author_user_id: str, client_message_id: str
    ) -> Message | None: ...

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
        """Grava a mensagem com o proximo `seq` da conversa e a data e hora do servidor.

        `message_id` (SPEC-029, A2) e o identificador gerado antes da gravacao, ja usado
        no vinculo dos anexos; ausente, o repositorio gera um.

        `search_text` (SPEC-033) e o texto buscavel, calculado por `search_document` na
        camada de aplicacao e gravado na mesma instrucao; nulo, a mensagem so e achada
        depois da rotina `backfill_search_text`.

        Trava a conversa, atualiza `last_seq`, `last_message_at` e `last_activity_at` na
        mesma transacao. Se o mesmo autor ja gravou o mesmo `clientMessageId`, inclusive
        numa transacao concorrente, nada e gravado: devolve a mensagem existente e False.
        """
        ...

    def get(self, message_id: str) -> Message | None: ...

    # --- SPEC-030 (T050 a T052): citacao e thread ---------------------------------------

    def get_many(self, message_ids: Sequence[str]) -> dict[str, Message]:
        """As mensagens dos ids, numa consulta; as que nao existem (expurgadas) ficam fora."""
        ...

    def thread_summaries(
        self, conversation_id: str, root_ids: Sequence[str], ranges: Sequence[SeqRange]
    ) -> dict[str, ThreadSummary]:
        """Por raiz, as respostas nao excluidas dentro das faixas e a mais recente, numa
        consulta (`GROUP BY thread_root_id`); raiz sem resposta visivel fica fora."""
        ...

    def thread_reply_author_ids(self, root_id: str) -> list[str]:
        """Autores das respostas da thread, na ordem da primeira resposta de cada um."""
        ...

    def list_thread(
        self,
        conversation_id: str,
        root_id: str,
        ranges: Sequence[SeqRange],
        after_seq: int,
        limit: int,
    ) -> tuple[list[Message], bool]:
        """Respostas da thread dentro das faixas, com `seq > after_seq`, da mais antiga
        para a mais recente, e se ha mais."""
        ...

    def list_window(
        self,
        conversation_id: str,
        ranges: Sequence[SeqRange],
        mode: WindowMode,
        point: int | None,
        limit: int,
    ) -> MessageWindow[Message]:
        """Janela de mensagens dentro das faixas visiveis (SPEC-026, pesquisa R2).

        So mensagens com `seq` dentro de `ranges` (`visible_ranges`); sem faixa, nada. Os
        itens vem em ordem crescente de `seq`, com `hasMoreBefore` e `hasMoreAfter`.
        """
        ...

    def facts_for(
        self, user_id: str, periods: Sequence[tuple[str, Sequence[SeqRange], int]]
    ) -> dict[str, ConversationMessageFacts]:
        """Por conversa `(id, faixas visiveis, last_read_seq)` de `user_id`.

        A ultima mensagem e a ultima dentro das faixas; a nao lida so conta na faixa do
        periodo vigente (`up_to_seq` nulo), acima de `last_read_seq` (SPEC-026, R1).
        """
        ...

    def advance_read(
        self, conversation_id: str, user_id: str, last_read_seq: int
    ) -> ReadAdvance | None:
        """Avanca o `last_read_seq` do periodo vigente, so para cima e ate o `last_seq`.

        Trava a linha da participacao e devolve a marca anterior e a nova (SPEC-025, T011),
        ou `None` sem periodo vigente.
        """
        ...

    def retention_cutoff(self, retention_months: int) -> datetime:
        """Corte do expurgo: `now() - make_interval(months => retention_months)`, no banco.

        SPEC-026, pesquisa R7; o caso de uso fica em `application/message_purge.py`.
        """
        ...

    def lock_expired_batch(self, cutoff: datetime, limit: int) -> list[str]:
        """Ids de ate `limit` mensagens com `created_at < cutoff`, das mais antigas.

        As linhas ficam travadas ate o fim da transacao (`FOR UPDATE SKIP LOCKED`): outra
        execucao ao mesmo tempo pula as linhas travadas, sem esperar nem repetir.
        """
        ...

    def delete_messages(self, message_ids: Sequence[str]) -> int:
        """Apaga as mensagens pelos ids e devolve quantas foram apagadas."""
        ...

    def get_many_by_seq(
        self, keys: Sequence[tuple[str, int]]
    ) -> dict[tuple[str, int], Message]:
        """Mensagens por `(conversation_id, seq)`, numa consulta; a chave sem mensagem
        nao volta. Base do `excerpt` de Solicitacoes (SPEC-023)."""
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

    def save_edit(
        self,
        message_id: str,
        body: str,
        edited_at: datetime,
        mentions: tuple[dict[str, object], ...] | None = None,
        *,
        search_text: str | None = None,
    ) -> None:
        """Grava o texto novo, as mencoes dele (SPEC-030; nenhuma, sem lista) e `edited_at`.
        `seq`, `last_message_at` e `last_activity_at` nao mudam (pesquisa R5).

        `search_text` (SPEC-033) e sempre regravado: o texto da versao anterior nunca fica
        no indice (ADR-059, item 6). Sem ele, a coluna fica nula ate o preenchimento."""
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
        self,
        message_id: str,
        body: str,
        *,
        replaced_at: datetime,
        edited_by_user_id: str,
    ) -> None:
        """Grava o texto substituido com o proximo numero de versao da mensagem (1 para o
        texto original). Quem chama ja tem a linha da mensagem travada
        (`MessageRepository.lock_for_change`), entao as edicoes simultaneas numeram em
        ordem, sem repetir."""
        ...


class RealtimeRepository(Protocol):
    """Tickets da conexao em tempo real (`realtime_tickets`) e destinatarios - SPEC-024."""

    def save_ticket(
        self,
        ticket: IssuedTicket,
        user_id: str,
        session_id: str,
        can_contact_restricted: bool = False,
    ) -> None: ...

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
class ReceiptChange:
    """Recibos que mudaram numa gravacao (SPEC-025): o intervalo de `seq` das mensagens
    afetadas, que vai no aviso `receipts`, e quantas foram."""

    from_seq: int
    to_seq: int
    messages: int


@dataclass(frozen=True, slots=True)
class ReceiptCounts:
    """Contagens do status resumido de uma mensagem (data-model, "Status resumido"):
    quantos participantes do envio contam e, entre eles, quantos receberam e leram."""

    counting: int
    delivered: int
    read: int


@dataclass(frozen=True, slots=True)
class MessageReceipts:
    """Os periodos que podem cobrir o envio de uma mensagem e os recibos dela, por
    destinatario, para "Informacoes da mensagem" e o evento de recibo."""

    periods: tuple[ParticipationPeriod, ...]
    receipts: dict[str, Receipt]


@dataclass(frozen=True, slots=True)
class RecipientReceipt:
    """O recibo de um destinatario numa mensagem de outro autor, para o evento
    `receipt.updated` (SPEC-025, T030)."""

    message_id: str
    seq: int
    author_user_id: str
    delivered_at: datetime
    read_at: datetime | None


class ReceiptRepository(Protocol):
    """Recibos de entrega e leitura (`message_receipts`) e a marca `delivered_seq` da
    participacao - SPEC-025.

    As gravacoes so preenchem o que esta nulo: `delivered_at` e `read_at` nunca voltam
    nem mudam de valor. A data e hora e a do relogio do banco. Quem chama confere o tipo
    da conversa (nunca canal); o repositorio grava so mensagens de outro autor gravadas a
    partir da entrada do periodo vigente de quem recebe.
    """

    def record_delivery(
        self, conversation_id: str, message_id: str, recipient_user_id: str
    ) -> bool:
        """Grava a entrega de uma mensagem (`confirmDelivery`), sem mexer em
        `delivered_seq`. Devolve se o recibo foi criado agora."""
        ...

    def record_delivery_up_to(
        self, conversation_id: str, recipient_user_id: str, up_to_seq: int
    ) -> ReceiptChange | None:
        """Entrega implicita: grava a entrega das mensagens com `seq` em
        (`delivered_seq`, `up_to_seq`] e avanca `delivered_seq`, limitado ao `last_seq`.
        Trava a linha da participacao. Devolve `None` quando nenhum recibo mudou."""
        ...

    def record_read(
        self,
        conversation_id: str,
        recipient_user_id: str,
        after_seq: int,
        up_to_seq: int,
        *,
        hide_read: bool = False,
    ) -> ReceiptChange | None:
        """Leitura das mensagens com `seq` em (`after_seq`, `up_to_seq`]: `read_at` e, se
        faltava, `delivered_at`. Com `hide_read` (Solicitacoes, DEC-015 q6), so a entrega.
        Avanca `delivered_seq` ate `up_to_seq`. Devolve `None` quando nenhum recibo mudou."""
        ...

    def record_read_on_accept(
        self, conversation_id: str, recipient_user_id: str
    ) -> ReceiptChange | None:
        """Leitura no aceite (decisao D4): `read_at` agora nas mensagens do colega com
        `seq` ate o `last_read_seq` de quem aceitou e `read_at` nulo."""
        ...

    def counts_for_messages(
        self, conversation_id: str, message_ids: Sequence[str]
    ) -> dict[str, ReceiptCounts]:
        """Contagens do status resumido de cada mensagem, numa consulta so (uma pagina)."""
        ...

    def message_receipts(
        self, conversation_id: str, message_id: str
    ) -> MessageReceipts:
        """Periodos da conversa e recibos de uma mensagem."""
        ...

    def recipient_receipts(
        self,
        conversation_id: str,
        recipient_user_id: str,
        from_seq: int,
        to_seq: int,
        author_user_ids: Sequence[str],
    ) -> list[RecipientReceipt]:
        """Recibos de `recipient_user_id` nas mensagens com `seq` de `from_seq` a `to_seq`
        cujos autores estao em `author_user_ids`, em ordem de `seq`, sem as excluidas, que
        nao mostram status (SPEC-031) - SPEC-025, T030."""
        ...


# Situacao de Solicitacoes do colaborador numa conversa (SPEC-023, `request_status`).
REQUEST_STATUS_ACCEPTED = "accepted"


class RequestStatusReader(Protocol):
    """Le a situacao de Solicitacoes de um colaborador numa conversa (SPEC-023), na
    transacao de quem chama. Sem o estado (grupo e canal), `accepted`."""

    def request_status(
        self, repositories: Repositories, conversation_id: str, user_id: str
    ) -> str: ...


class MuteRepository(Protocol):
    """Silêncio das conversas (`conversation_mutes`) e total de não lidas (SPEC-028, R1 e
    R2). Vale só o silêncio do período vigente, ainda no prazo pelo relógio do banco."""

    def save(
        self, conversation_id: str, user_id: str, duration: MuteDuration
    ) -> ConversationMute | None:
        """Grava ou substitui o silêncio do período vigente, com o prazo contado de agora
        pelo relógio do banco. Sem período vigente, nada é gravado e volta `None`."""
        ...

    def delete(self, conversation_id: str, user_id: str) -> bool:
        """Tira o silêncio do período vigente; devolve se havia um ainda valendo."""
        ...

    def current_for(
        self, user_id: str, conversation_ids: Sequence[str]
    ) -> dict[str, ConversationMute]:
        """Os silêncios que valem agora nos períodos vigentes de `user_id`, por conversa."""
        ...

    def unread_counts(
        self, user_id: str, conversation_ids: Sequence[str]
    ) -> dict[str, int]:
        """As não lidas dos períodos vigentes de `user_id`, por conversa: `last_seq -
        last_read_seq` sem as respostas em thread (SPEC-030, N7)."""
        ...

    def unread_total(self, user_id: str) -> int:
        """Soma das não lidas dos períodos vigentes de `user_id`, sem as conversas
        silenciadas e só com solicitação aceita ou sem solicitação (SPEC-023)."""
        ...

    def notification_recipients(self, conversation_id: str) -> list[RecipientFacts]:
        """Os participantes vigentes da conversa, com as não lidas e se o silêncio vale
        agora, para o aviso da mensagem nova (SPEC-028, pesquisa R5)."""
        ...


@dataclass(frozen=True, slots=True)
class VerifyingAttachment:
    """Anexo em verificacao, para a rotina `verify_attachments` (SPEC-029, R4)."""

    id: str
    message_id: str
    conversation_id: str
    file_id: str
    type: AttachmentType
    status_changed_at: datetime


@dataclass(frozen=True, slots=True)
class PendingUnlink:
    """Desvinculo pendente (`pending_file_unlinks`; SPEC-029, R6)."""

    file_id: str
    message_id: str


class AttachmentRepository(Protocol):
    """Anexos das mensagens e desvinculos pendentes (SPEC-029, data-model.md)."""

    def add(
        self, message_id: str, attachments: Sequence[NewAttachment]
    ) -> tuple[Attachment, ...]: ...

    def now(self) -> datetime:
        """O relogio do banco."""
        ...

    def lock_verifying_batch(
        self, limit: int, after: tuple[datetime, str] | None = None
    ) -> list[VerifyingAttachment]:
        """Os `verifying` mais antigos depois de `after` (`status_changed_at`, `id`),
        travados com `SKIP LOCKED`."""
        ...

    def finish_verification(
        self,
        attachment_id: str,
        status: AttachmentStatus,
        *,
        content_type: str | None = None,
        size_bytes: int | None = None,
    ) -> bool:
        """Estado final do anexo ainda `verifying`; `False` se outro ja o mudou."""
        ...

    def queue_unlinks(self, items: Sequence[PendingUnlink]) -> None: ...

    def queue_unlinks_for_messages(self, message_ids: Sequence[str]) -> int: ...

    def pending_unlinks(self, limit: int) -> list[PendingUnlink]: ...

    def remove_pending_unlink(self, item: PendingUnlink) -> None: ...

    def record_unlink_failure(self, item: PendingUnlink) -> None: ...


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
    # SPEC-025 (T009): recibos de entrega e leitura.
    receipts: ReceiptRepository
    # SPEC-030 (T021): reacoes as mensagens.
    reactions: ReactionRepository
    # SPEC-033 (T011): busca no historico, so leitura.
    message_search: MessageSearchRepository
    # SPEC-027 (T008): linhas de presenca; a inativacao as apaga na mesma transacao.
    presence: PresenceRepository
    # SPEC-028 (T005): silencio das conversas e total de nao lidas.
    mutes: MuteRepository
    # SPEC-028 (T032): o aviso da mensagem entra na transacao dela (pesquisa R4).
    notification_outbox: NotificationOutboxWriter
    # SPEC-030 (T075): um aviso "criou a tarefa" por tarefa e conversa (N9).
    task_notices: TaskNoticeRepository
    # SPEC-029: anexos das mensagens e desvinculos pendentes.
    attachments: AttachmentRepository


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

    def get_current(
        self, conversation_id: str, message_id: str
    ) -> PinnedMessageRecord | None: ...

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

    def marks_for(
        self, user_id: str, message_ids: Sequence[str]
    ) -> dict[str, ViewerMarks]:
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

    def get_category(
        self, user_id: str, category_id: str
    ) -> MessageCategoryRecord | None:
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


# SPEC-030: reacoes (modelo de dados, `message_reactions`; pesquisa R1).


class ReactionChange(StrEnum):
    """O que a gravacao da reacao mudou."""

    SET = "set"
    CHANGE = "change"
    UNCHANGED = "unchanged"


@dataclass(frozen=True, slots=True)
class ReactionPageRecord:
    """Pagina de quem reagiu, da reacao mais recente para a mais antiga."""

    items: tuple[ReactionRow, ...]
    has_more: bool


class ReactionRepository(Protocol):
    """Reacoes das mensagens (`message_reactions`), uma por pessoa por mensagem."""

    def save(self, message_id: str, user_id: str, emoji: str) -> ReactionChange:
        """Grava ou troca a reacao na mesma instrucao; o mesmo emoji nao muda nada."""
        ...

    def delete(self, message_id: str, user_id: str) -> bool:
        """Retira; devolve False se a pessoa nao tinha reacao."""
        ...

    def counts_for(self, message_ids: Sequence[str]) -> dict[str, list[ReactionCount]]:
        """Totais por emoji de cada mensagem, em uma consulta; sem reacao, fora do dicionario."""
        ...

    def mine_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, str]:
        """O emoji da pessoa em cada mensagem a que reagiu."""
        ...

    def list_page(
        self,
        message_id: str,
        emoji: str | None,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> ReactionPageRecord:
        """`after` e o cursor `(created_at, user_id)` da ultima reacao vista."""
        ...


# SPEC-030 (T075): avisos de tarefa criada (`task_notices`; pesquisa R7).


class TaskNoticeRepository(Protocol):
    def find_message_id(self, conversation_id: str, task_id: str) -> str | None:
        """A mensagem do aviso ja publicado para a tarefa nesta conversa."""
        ...

    def add(self, conversation_id: str, task_id: str, message_id: str) -> None:
        """Registra o aviso; chamado na transacao da mensagem, sob a trava da conversa."""
        ...


# SPEC-033: busca no historico (pesquisa R3, R4 e R5). So leitura: nada aqui grava.


@dataclass(frozen=True, slots=True)
class MessageSearchFilters:
    """Filtros de `searchMessages`; `None` e o filtro ausente (R4)."""

    sender_id: str | None = None
    created_from: datetime | None = None
    created_to: datetime | None = None
    conversation_id: str | None = None
    category_id: str | None = None

    def any(self) -> bool:
        return any(
            value is not None
            for value in (
                self.sender_id,
                self.created_from,
                self.created_to,
                self.conversation_id,
                self.category_id,
            )
        )


@dataclass(frozen=True, slots=True)
class MessageSearchHit:
    """Mensagem encontrada e o estado da solicitacao de quem busca, so quando ainda nao
    aceita (`pending` ou `archived`)."""

    message: Message
    request_status: str | None = None


@dataclass(frozen=True, slots=True)
class MessageSearchPageRecord:
    """Resultados da mais recente para a mais antiga, e se ha mais alem deles."""

    items: tuple[MessageSearchHit, ...]
    has_more: bool


class MessageSearchRepository(Protocol):
    """Consultas da busca, sempre recortadas pelos periodos de quem busca (R3)."""

    def search(
        self,
        user_id: str,
        search: SearchText | None,
        filters: MessageSearchFilters,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> MessageSearchPageRecord:
        """Mensagens que a pessoa le e que atendem ao texto e aos filtros.

        So dentro dos periodos dela (`seq > joined_seq` e ate `left_seq`), sem a excluida,
        sem a mensagem sem texto e sem a conversa que ela excluiu de Solicitacoes.
        `search` e o texto de `text_query` (frase por comeco de palavra); `None`, so os
        filtros. `after` e o cursor
        `(created_at, id)` do ultimo item visto. A categoria ja foi conferida como da
        pessoa por quem chama. A conversa que a pessoa nao le devolve pagina vazia.
        """
        ...

    def people_ids(self, user_id: str) -> list[str]:
        """Quem esteve nas conversas da pessoa enquanto ela as podia ler (sobreposicao dos
        periodos, em `seq`), sem as conversas que ela excluiu de Solicitacoes (R5). A
        propria pessoa entra, se tem conversa."""
        ...
