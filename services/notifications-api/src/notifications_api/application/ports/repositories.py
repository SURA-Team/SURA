"""Portas dos repositorios do notifications-api e da unidade de trabalho (SPEC-040, T020).

Eventos (`notification_events`), avisos (`notifications`) e aparelhos (`push_devices`),
conforme o data-model.md. A unidade de trabalho abre uma transacao para os tres: o
despacho grava os avisos e conclui o evento na mesma transacao (D4, passo 4).
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class NewEvent:
    """Evento validado pela publicacao; `payload` guarda os dados ate o despacho (D15)."""

    module: str
    event_key: str
    type: str
    occurred_at: datetime
    payload: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class PendingEvent:
    """Evento reservado para o despacho, com os dados como recebidos."""

    id: uuid.UUID
    module: str
    event_key: str
    type: str
    occurred_at: datetime
    payload: Mapping[str, Any]
    attempts: int
    received_at: datetime


@dataclass(frozen=True, slots=True)
class NewNotification:
    """Aviso da central, com titulo e resumo ja montados pelo catalogo."""

    id: uuid.UUID
    event_id: uuid.UUID
    recipient_id: str
    module: str
    type: str
    item_id: str
    group_key: str
    title: str
    summary: str
    actor_id: str | None
    actor_name: str | None
    target_screen: str
    target_params: Mapping[str, str]
    occurred_at: datetime
    created_at: datetime


@dataclass(frozen=True, slots=True)
class StoredNotification:
    """Aviso lido da central, para a lista (D10)."""

    id: uuid.UUID
    type: str
    module: str
    item_id: str
    title: str
    summary: str
    actor_id: str | None
    actor_name: str | None
    target_screen: str
    target_params: Mapping[str, str]
    occurred_at: datetime
    read_at: datetime | None
    # Chave do grupo do push (D7); a central a recebe como `groupId` (DEC-115, q2).
    group_key: str | None = None


@dataclass(frozen=True, slots=True)
class ModuleUnread:
    """Nao lidos de um modulo: avisos e itens distintos (D10)."""

    module: str
    unread_count: int
    unread_item_count: int


@dataclass(frozen=True, slots=True)
class RegisteredDevice:
    """Registro de aparelho para push (D9); `device_key` e o SHA-256 do identificador."""

    id: uuid.UUID
    device_key: str
    user_id: str
    platform: str
    push_token: str
    push_token_hash: str
    registered_at: datetime
    expires_at: datetime


class EventRepository(Protocol):
    def add(self, event: NewEvent, received_at: datetime) -> uuid.UUID | None:
        """Grava o evento e devolve o id; `None`, sem gravar, se o modulo ja tem a chave."""
        ...

    def reserve(
        self,
        now: datetime,
        lease_until: datetime,
        limit: int,
        event_ids: Sequence[uuid.UUID] | None = None,
    ) -> list[PendingEvent]:
        """Reserva eventos pendentes, sem esperar os que outro processo ja reservou (D4).

        Com `event_ids`, so esses (o despacho imediato depois do 202). Cada reserva conta
        uma tentativa e vale ate `lease_until`; vencida, o evento volta a ser reservavel.
        """
        ...

    def release(self, event_id: uuid.UUID, next_attempt_at: datetime) -> None:
        """Devolve o evento para a espera, sem a reserva (Usuarios fora, por exemplo)."""
        ...

    def complete(self, event_id: uuid.UUID, processed_at: datetime) -> bool:
        """Conclui o evento e apaga os dados dele (`payload` nulo; D15).

        Devolve `False` quando outro despachante ja o concluiu: o push nao sai de novo.
        """
        ...

    def delete_older_than(self, cutoff: datetime, limit: int) -> int:
        """Apaga ate `limit` eventos com `occurred_at` antes de `cutoff`, pendentes ou nao.

        O evento que ainda tem aviso na central fica: ele sai depois dos avisos (D15).
        Devolve quantos saiu.
        """
        ...


class NotificationRepository(Protocol):
    def add_many(self, notifications: Sequence[NewNotification]) -> list[uuid.UUID]:
        """Grava os avisos; o par evento e destinatario repetido fica de fora.

        Devolve os identificadores dos avisos gravados agora.
        """
        ...

    def count_group(
        self, recipient_id: str, module: str, group_key: str, since: datetime
    ) -> dict[str, int]:
        """Quantos avisos de cada tipo o grupo do destinatario tem desde `since` (D7)."""
        ...

    def count_group_items(
        self, recipient_id: str, module: str, group_key: str, since: datetime
    ) -> int:
        """Quantos itens distintos o grupo do destinatario tem desde `since` (D7)."""
        ...

    # Central (D10 e D11). `since` e o inicio da guarda: o aviso mais antigo fica de fora
    # mesmo antes da rotina apaga-lo (FR-019).

    def page(
        self,
        recipient_id: str,
        since: datetime,
        before: tuple[datetime, uuid.UUID] | None,
        limit: int,
    ) -> list[StoredNotification]:
        """Avisos do mais novo para o mais antigo, por `occurred_at` e `id`, antes do cursor."""
        ...

    def unread_by_module(self, recipient_id: str, since: datetime) -> list[ModuleUnread]:
        """Nao lidos por modulo, so dos modulos que tem algum."""
        ...

    def unread_items(
        self, recipient_id: str, module: str, since: datetime, limit: int
    ) -> list[str]:
        """Itens do modulo com aviso nao lido, do aviso mais novo para o mais antigo."""
        ...

    def mark_read(
        self,
        recipient_id: str,
        since: datetime,
        read_at: datetime,
        *,
        notification_ids: Sequence[uuid.UUID] | None = None,
        module: str | None = None,
        item_ids: Sequence[str] | None = None,
    ) -> int:
        """Marca como lidos os nao lidos do destinatario; sem filtro, todos.

        O aviso ja lido mantem `read_at`; o de outra pessoa ou vencido fica de fora.
        Devolve quantos mudaram.
        """
        ...

    def unread_count(self, recipient_id: str, since: datetime) -> int:
        """Total de avisos nao lidos do destinatario."""
        ...

    def delete_older_than(self, cutoff: datetime, limit: int) -> int:
        """Apaga ate `limit` avisos com `occurred_at` antes de `cutoff` (D15; FR-019)."""
        ...


class PushDeviceRepository(Protocol):
    def register(self, device: RegisteredDevice) -> None:
        """Grava ou renova o aparelho; o mesmo aparelho ou o mesmo token sai de onde estava."""
        ...

    def remove(self, device_key: str, user_id: str) -> None:
        """Apaga o registro do aparelho so se for de `user_id`; o resto fica como esta."""
        ...

    def active_for_users(
        self, user_ids: Sequence[str], now: datetime
    ) -> list[RegisteredDevice]:
        """Aparelhos dos usuarios com o registro ainda valido em `now`."""
        ...

    def delete_for_users(self, user_ids: Sequence[str]) -> int:
        """Apaga os aparelhos dos usuarios (inativados; D5). Devolve quantos saiu."""
        ...

    def delete(self, device_id: uuid.UUID) -> None:
        """Apaga um registro (token recusado pelo fornecedor; D8)."""
        ...

    def delete_expired(self, now: datetime, limit: int) -> int:
        """Apaga ate `limit` registros com `expires_at` ate `now` (D9). Devolve quantos."""
        ...


@dataclass(frozen=True, slots=True)
class Repositories:
    events: EventRepository
    notifications: NotificationRepository
    devices: PushDeviceRepository


class UnitOfWork(Protocol):
    def __call__(self) -> AbstractContextManager[Repositories]:
        """Abre a transacao: confirma ao sair sem erro e desfaz tudo se houver erro."""
        ...
