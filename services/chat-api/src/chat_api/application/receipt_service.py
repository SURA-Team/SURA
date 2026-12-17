"""Recibos de entrega e leitura (SPEC-025, T015): a regra de gravacao num lugar so.

Origens (modelo de dados, "Gravacao dos recibos"; pesquisa R1 a R3 e R6):

- `confirm`: o aparelho confirma pelo WebSocket uma mensagem recebida (`confirmDelivery`,
  decisao D1). Confirmacao invalida, repetida ou de mensagem que a pessoa nao ve e
  ignorada, sem erro;
- `fetch`: entrega implicita ao buscar (decisao D2), numa transacao curta propria. Uma
  falha nao falha a consulta de quem chamou: so o log `chat_receipts_failed`;
- `read`: o `last_read_seq` avancou (`markConversationRead` ou `sendMessage`), na
  transacao de quem chamou. Em Solicitacoes (`RequestStatusReader` diferente de
  `accepted`), so a entrega (DEC-015 q6, decisao D4);
- `accept`: quem recebe aceitou a conversa em Solicitacoes (T058, decisao D4): a leitura
  do que ja estava na tela, com a hora do aceite. Chamado no aceite da SPEC-023 e na
  passagem a `accepted` pelo envio da resposta (T059).

"Informacoes da mensagem" (`getMessageInfo`, T044; pesquisa R8) tambem mora aqui: so o
autor ve quem recebeu e quem leu (FR-007), nunca no canal (FR-004).

Nunca no canal (FR-004, DEC-006 q1) nem do proprio autor; so mensagens gravadas a partir
da entrada de quem recebe (DEC-017 q3). Cada gravacao que muda algum recibo manda, na
mesma transacao, o aviso `receipts` entre instancias, que so sai depois do commit.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    MessageNotFoundError,
)
from chat_api.application.ports.repositories import (
    REQUEST_STATUS_ACCEPTED,
    ReceiptChange,
    Repositories,
    RequestStatusReader,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.conversation import Conversation, ConversationType
from chat_api.domain.message import Message
from chat_api.domain.receipts import (
    DeliveryStatus,
    DeliverySummary,
    conversation_has_receipts,
    may_record,
    send_participants,
    summarize,
    summary_from_counts,
)

ORIGIN_CONFIRM = "confirm"
ORIGIN_FETCH = "fetch"
ORIGIN_READ = "read"
ORIGIN_ACCEPT = "accept"
# Perfil de quem nao tem mais cadastro no Servico de Usuarios, como o autor em
# `profile_or_unavailable` (message_service).
_INACTIVE = "inactive"


class ReceiptLogPort(Protocol):
    """Log tecnico dos recibos (pesquisa R14), sem texto de mensagem."""

    def recorded(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        origin: str,
        messages: int,
    ) -> None: ...

    def failed(
        self,
        *,
        correlation_id: str | None,
        origin: str,
        error_type: str,
        conversation_id: str | None = None,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class ImplicitDelivery:
    """Uma conversa devolvida a quem consulta e ate onde ela chegou (decisao D2)."""

    conversation_id: str
    conversation_type: ConversationType
    up_to_seq: int


@dataclass(frozen=True, slots=True)
class MessageRecipientView:
    """`MessageRecipient` do contrato: um participante do envio."""

    profile: ChatProfile
    delivered_at: datetime | None
    read_at: datetime | None
    left_at: datetime | None


@dataclass(frozen=True, slots=True)
class MessageInfoView:
    """`MessageInfo` do contrato (pesquisa R8)."""

    message_id: str
    conversation_id: str
    seq: int
    delivery_status: DeliveryStatus
    recipients: tuple[MessageRecipientView, ...]


class ReceiptService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        request_status: RequestStatusReader,
        log: ReceiptLogPort,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._request_status = request_status
        self._log = log

    def confirm_delivery(
        self, user_id: str, message_id: str, correlation_id: str | None
    ) -> bool:
        """Grava a entrega de uma mensagem confirmada pela conexao de `user_id`.

        Devolve se algum recibo mudou. Nunca levanta erro: a confirmacao invalida e
        ignorada, e a falha do banco fica no log.
        """

        conversation_id: str | None = None
        try:
            with self._unit_of_work() as repos:
                message = repos.messages.get(message_id)
                if message is None:
                    return False
                conversation_id = message.conversation_id
                conversation = repos.conversations.get(conversation_id)
                participation = repos.conversations.get_current_participation(
                    conversation_id, user_id
                )
                if (
                    conversation is None
                    or participation is None
                    or not may_record(
                        conversation_type=conversation.shape.type,
                        recipient_user_id=user_id,
                        author_user_id=message.author_user_id,
                        message_created_at=message.created_at,
                        recipient_joined_at=participation.joined_at,
                    )
                ):
                    return False
                if not repos.receipts.record_delivery(conversation_id, message.id, user_id):
                    return False
                repos.notifier.notify_receipts(
                    conversation_id, user_id, message.seq, message.seq, correlation_id
                )
        except Exception as exc:  # noqa: BLE001 - a confirmacao nunca derruba a conexao
            self._log.failed(
                correlation_id=correlation_id,
                origin=ORIGIN_CONFIRM,
                error_type=type(exc).__name__,
                conversation_id=conversation_id,
            )
            return False
        self._log.recorded(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            origin=ORIGIN_CONFIRM,
            messages=1,
        )
        return True

    def record_implicit_delivery(
        self,
        user_id: str,
        deliveries: Sequence[ImplicitDelivery],
        correlation_id: str | None,
    ) -> None:
        """Entrega implicita ao buscar, numa transacao curta propria (decisao D2).

        So conversas 1 pra 1 e grupos. Uma falha nao chega a quem chamou: a entrega fica
        para a proxima busca ou confirmacao.
        """

        targets = [
            d
            for d in deliveries
            if d.up_to_seq > 0 and conversation_has_receipts(d.conversation_type)
        ]
        if not targets:
            return
        recorded: list[tuple[str, ReceiptChange]] = []
        try:
            with self._unit_of_work() as repos:
                for target in targets:
                    change = repos.receipts.record_delivery_up_to(
                        target.conversation_id, user_id, target.up_to_seq
                    )
                    if change is None:
                        continue
                    repos.notifier.notify_receipts(
                        target.conversation_id,
                        user_id,
                        change.from_seq,
                        change.to_seq,
                        correlation_id,
                    )
                    recorded.append((target.conversation_id, change))
        except Exception as exc:  # noqa: BLE001 - a consulta de quem chamou nao falha
            self._log.failed(
                correlation_id=correlation_id,
                origin=ORIGIN_FETCH,
                error_type=type(exc).__name__,
            )
            return
        for conversation_id, change in recorded:
            self._log.recorded(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                origin=ORIGIN_FETCH,
                messages=change.messages,
            )

    def delivery_summaries(
        self,
        repos: Repositories,
        *,
        conversation: Conversation,
        viewer_user_id: str,
        messages: Sequence[Message],
    ) -> dict[str, DeliverySummary]:
        """`deliveryStatus` das mensagens de `viewer_user_id` numa pagina, numa consulta so
        (data-model, "Status resumido"), e, so no grupo, `readCount` e `recipientsCount`
        (DEC-085 q1). Nada para o canal (FR-004), para as mensagens de outros autores
        (FR-007) nem para a excluida (SPEC-031)."""

        if not conversation_has_receipts(conversation.shape.type):
            return {}
        own = [
            m.id
            for m in messages
            if m.author_user_id == viewer_user_id and not m.is_deleted
        ]
        if not own:
            return {}
        counts = repos.receipts.counts_for_messages(conversation.id, own)
        summaries: dict[str, DeliverySummary] = {}
        for message_id in own:
            item = counts.get(message_id)
            summaries[message_id] = summary_from_counts(
                conversation.shape.type,
                counting=item.counting if item is not None else 0,
                delivered=item.delivered if item is not None else 0,
                read=item.read if item is not None else 0,
            )
        return summaries

    def record_read(
        self,
        repos: Repositories,
        *,
        conversation: Conversation,
        recipient_user_id: str,
        previous_seq: int,
        current_seq: int,
        correlation_id: str | None,
    ) -> ReceiptChange | None:
        """Leitura das mensagens com `seq` em (`previous_seq`, `current_seq`], na
        transacao de quem avancou o `last_read_seq` (pesquisa R3).

        Em Solicitacoes, so a entrega: a leitura espera o aceite (DEC-015 q6, D4).
        """

        if current_seq <= previous_seq or not conversation_has_receipts(
            conversation.shape.type
        ):
            return None
        hide_read = (
            self._request_status.request_status(repos, conversation.id, recipient_user_id)
            != REQUEST_STATUS_ACCEPTED
        )
        change = repos.receipts.record_read(
            conversation.id,
            recipient_user_id,
            previous_seq,
            current_seq,
            hide_read=hide_read,
        )
        if change is None:
            return None
        repos.notifier.notify_receipts(
            conversation.id, recipient_user_id, change.from_seq, change.to_seq, correlation_id
        )
        self._log.recorded(
            correlation_id=correlation_id,
            conversation_id=conversation.id,
            origin=ORIGIN_READ,
            messages=change.messages,
        )
        return change

    def record_read_on_accept(
        self,
        repos: Repositories,
        *,
        conversation: Conversation,
        recipient_user_id: str,
        correlation_id: str | None,
    ) -> ReceiptChange | None:
        """Leitura no aceite (T058, decisao D4; data-model, "Gravacao dos recibos"): as
        mensagens do colega ate o `last_read_seq` de quem aceitou, ainda sem `read_at`,
        passam a lidas com a hora do aceite, inclusive as anteriores ao aceite que ja
        estavam na tela (cenario 3.3). Na transacao do aceite (`acceptConversationRequest`)
        ou do envio da resposta (T059). Nunca no canal (FR-004).
        """

        if not conversation_has_receipts(conversation.shape.type):
            return None
        change = repos.receipts.record_read_on_accept(conversation.id, recipient_user_id)
        if change is None:
            return None
        repos.notifier.notify_receipts(
            conversation.id, recipient_user_id, change.from_seq, change.to_seq, correlation_id
        )
        self._log.recorded(
            correlation_id=correlation_id,
            conversation_id=conversation.id,
            origin=ORIGIN_ACCEPT,
            messages=change.messages,
        )
        return change

    def get_message_info(
        self,
        user_id: str,
        conversation_id: str,
        message_id: str,
        *,
        profiles: ProfileResolver,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessageInfoView:
        """"Informacoes da mensagem" (T044; pesquisa R8, decisao D5).

        Ordem das recusas: conversa (404 `CONVERSATION_NOT_FOUND`), mensagem (404
        `MESSAGE_NOT_FOUND`, inclusive a excluida, que nao tem status, SPEC-031) e regra
        da conversa (409 `CONVERSATION_ACTION_NOT_ALLOWED`, para outro autor, FR-007, e
        para o canal, FR-004). Sem o Servico de Usuarios, `DependencyUnavailableError`
        (503). Em Solicitacoes, `readAt` fica ausente porque a leitura nao e gravada antes
        do aceite (DEC-015 q6, decisao D4).
        """

        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            participation = (
                repos.conversations.get_current_participation(conversation_id, user_id)
                if conversation is not None
                else None
            )
            if conversation is None or participation is None:
                raise ConversationNotFoundError
            message = repos.messages.get(message_id)
            if (
                message is None
                or message.conversation_id != conversation.id
                or message.created_at < participation.joined_at
                or message.is_deleted
            ):
                raise MessageNotFoundError
            if (
                not conversation_has_receipts(conversation.shape.type)
                or message.author_user_id != user_id
            ):
                raise ConversationActionNotAllowedError
            stored = repos.receipts.message_receipts(conversation.id, message.id)

        participants = send_participants(
            author_user_id=message.author_user_id,
            created_at=message.created_at,
            periods=stored.periods,
            receipts=stored.receipts,
        )
        resolved = (
            profiles.resolve(
                [p.user_id for p in participants],
                access_token=access_token,
                correlation_id=correlation_id,
            )
            if participants
            else {}
        )
        recipients = [
            MessageRecipientView(
                profile=resolved.get(p.user_id)
                or ChatProfile(id=p.user_id, name="", status=_INACTIVE),
                delivered_at=p.receipt.delivered_at,
                read_at=p.receipt.read_at,
                left_at=p.left_at,
            )
            for p in participants
        ]
        return MessageInfoView(
            message_id=message.id,
            conversation_id=conversation.id,
            seq=message.seq,
            delivery_status=summarize(participants),
            recipients=tuple(sorted(recipients, key=_recipient_order)),
        )


def _recipient_order(recipient: MessageRecipientView) -> tuple:
    """Lidos, da leitura mais recente a mais antiga; depois os entregues, da entrega mais
    recente a mais antiga; por fim os sem entrega, por nome (pesquisa R8)."""

    name = (recipient.profile.name.casefold(), recipient.profile.id)
    if recipient.read_at is not None:
        return (0, -recipient.read_at.timestamp(), *name)
    if recipient.delivered_at is not None:
        return (1, -recipient.delivered_at.timestamp(), *name)
    return (2, 0.0, *name)
