"""Regras puras dos recibos de entrega e leitura (SPEC-025, modelo de dados e pesquisa R5).

- **Participantes do envio**: os periodos de participacao que cobrem o `created_at` da
  mensagem (`joined_at <= created_at` e `left_at` nulo ou posterior), menos o autor. Quem
  entrou depois nao aparece (cenario 2.5; DEC-017 q3).
- **Quem conta** para o status resumido (DEC-053 q1): os participantes do envio cujo
  periodo que cobre o envio continua aberto. Quem saiu e voltou conta como quem saiu: o
  periodo novo comeca depois da mensagem e nao a ve (decisao D7).
- **Status resumido** (FR-002, FR-008): `read` quando todos os que contam leram,
  `delivered` quando todos receberam, `sent` nos demais casos, inclusive sem ninguem que
  conte.
- **Quem grava**: nunca o autor, nunca no canal (FR-004, DEC-006 q1) e so para mensagens
  gravadas a partir da entrada de quem recebe (DEC-017 q3).

Sem banco nem HTTP: os repositorios e o `ReceiptService` aplicam o resultado.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from chat_api.domain.conversation import ConversationType


class DeliveryStatus(StrEnum):
    """`MessageDeliveryStatus` do Contrato OpenAPI de Chat."""

    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


@dataclass(frozen=True, slots=True)
class ParticipationPeriod:
    """O que o calculo precisa de um periodo de participacao."""

    user_id: str
    joined_at: datetime
    left_at: datetime | None = None

    def covers(self, at: datetime) -> bool:
        return self.joined_at <= at and (self.left_at is None or self.left_at > at)


@dataclass(frozen=True, slots=True)
class Receipt:
    """Recibo de um destinatario: entrega e leitura, se ja houve."""

    delivered_at: datetime | None = None
    read_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class SendParticipant:
    """Um participante do envio, com o recibo dele e se ainda conta para o resumo."""

    user_id: str
    receipt: Receipt
    # Fim do periodo que cobre o envio, so quando ele ja terminou (`MessageRecipient.leftAt`).
    left_at: datetime | None

    @property
    def counts(self) -> bool:
        return self.left_at is None


def send_participants(
    *,
    author_user_id: str,
    created_at: datetime,
    periods: Iterable[ParticipationPeriod],
    receipts: Mapping[str, Receipt],
) -> list[SendParticipant]:
    """Os participantes do envio de uma mensagem, um por colaborador (DEC-017 q3)."""

    participants: dict[str, SendParticipant] = {}
    for period in periods:
        if period.user_id == author_user_id or not period.covers(created_at):
            continue
        # Os periodos de um colaborador nao se sobrepoem: so um cobre o envio.
        participants[period.user_id] = SendParticipant(
            user_id=period.user_id,
            receipt=receipts.get(period.user_id, Receipt()),
            left_at=period.left_at,
        )
    return list(participants.values())


def status_from_counts(*, counting: int, delivered: int, read: int) -> DeliveryStatus:
    """O status resumido a partir das contagens de quem conta (data-model, "Status
    resumido"). `delivered` e `read` contam so entre os que contam."""

    if counting <= 0:
        return DeliveryStatus.SENT
    if read >= counting:
        return DeliveryStatus.READ
    if delivered >= counting:
        return DeliveryStatus.DELIVERED
    return DeliveryStatus.SENT


@dataclass(frozen=True, slots=True)
class DeliverySummary:
    """O resumo de uma mensagem para o autor: `deliveryStatus` e, so no grupo, o "Lida por
    X de Y" (`readCount` e `recipientsCount`, DEC-085 q1)."""

    status: DeliveryStatus
    read_count: int | None = None
    recipients_count: int | None = None


def summary_from_counts(
    conversation_type: ConversationType, *, counting: int, delivered: int, read: int
) -> DeliverySummary:
    """`deliveryStatus` mais as contagens, que so o grupo leva (DEC-085 q1). `counting` e
    a quantidade de participantes do envio que continuam (DEC-053 q1)."""

    status = status_from_counts(counting=counting, delivered=delivered, read=read)
    if conversation_type is not ConversationType.GROUP:
        return DeliverySummary(status)
    return DeliverySummary(status, read_count=read, recipients_count=counting)


def summarize(participants: Sequence[SendParticipant]) -> DeliveryStatus:
    """O status resumido de uma mensagem para o autor (FR-002, FR-008, DEC-053 q1)."""

    counting = [p for p in participants if p.counts]
    return status_from_counts(
        counting=len(counting),
        delivered=sum(1 for p in counting if p.receipt.delivered_at is not None),
        read=sum(1 for p in counting if p.receipt.read_at is not None),
    )


def conversation_has_receipts(conversation_type: ConversationType) -> bool:
    """So a conversa 1 pra 1 e o grupo tem recibo; o canal nao (FR-004, DEC-006 q1)."""

    return conversation_type is not ConversationType.CHANNEL


def may_record(
    *,
    conversation_type: ConversationType,
    recipient_user_id: str,
    author_user_id: str,
    message_created_at: datetime,
    recipient_joined_at: datetime,
) -> bool:
    """Se a entrega ou a leitura de uma mensagem por `recipient_user_id` pode ser gravada.

    `recipient_joined_at` e a entrada do periodo vigente de quem recebe.
    """

    return (
        conversation_has_receipts(conversation_type)
        and recipient_user_id != author_user_id
        and message_created_at >= recipient_joined_at
    )
