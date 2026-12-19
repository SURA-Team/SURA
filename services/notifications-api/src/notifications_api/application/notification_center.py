"""Central de notificacoes: lista, resumo, itens nao lidos e lido (SPEC-040, T068).

Cada operacao atua so sobre os avisos de quem pede (D2) e so sobre os ultimos 30 dias,
contados de `occurredAt`, mesmo que a rotina diaria de guarda atrase (FR-019; D15).

- A lista e paginada por cursor (`occurredAt` e `id`), 30 por pagina (D10). O cursor e
  opaco: a data e o id do ultimo aviso da pagina, em base64url.
- Os contadores sao calculados na leitura (D10).
- O lido mora so aqui, em `read_at`, e nao muda depois da primeira leitura (D11).
"""

from __future__ import annotations

import base64
import binascii
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from notifications_api.application.errors import InvalidFieldError
from notifications_api.application.ports.repositories import (
    ModuleUnread,
    StoredNotification,
    UnitOfWork,
)

DEFAULT_PAGE_SIZE = 30
UNREAD_ITEMS_LIMIT = 500
REASON_INVALID_FORMAT = "invalid_format"
_CURSOR_SEPARATOR = "|"


@dataclass(frozen=True, slots=True)
class NotificationPage:
    items: list[StoredNotification]
    next_cursor: str | None


@dataclass(frozen=True, slots=True)
class UnreadSummary:
    unread_count: int
    modules: list[ModuleUnread]


@dataclass(frozen=True, slots=True)
class UnreadItems:
    module: str
    item_ids: list[str]
    has_more: bool


def encode_cursor(occurred_at: datetime, notification_id: uuid.UUID) -> str:
    raw = f"{occurred_at.isoformat()}{_CURSOR_SEPARATOR}{notification_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    """Le o cursor; qualquer valor fora do formato e 400 em `cursor`, sem ecoar o valor."""

    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        occurred, _, identifier = raw.partition(_CURSOR_SEPARATOR)
        occurred_at = datetime.fromisoformat(occurred)
        if occurred_at.tzinfo is None:
            raise ValueError("cursor sem fuso")
        return occurred_at, uuid.UUID(identifier)
    except (ValueError, UnicodeError, binascii.Error) as exc:
        raise InvalidFieldError("cursor", REASON_INVALID_FORMAT) from exc


class NotificationCenter:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        clock: Callable[[], datetime],
        retention_days: int,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._retention = timedelta(days=retention_days)

    def _since(self, now: datetime) -> datetime:
        return now - self._retention

    def list(self, user_id: str, cursor: str | None, limit: int) -> NotificationPage:
        before = decode_cursor(cursor) if cursor is not None else None
        since = self._since(self._clock())
        with self._unit_of_work() as repositories:
            rows = repositories.notifications.page(user_id, since, before, limit + 1)
        items = rows[:limit]
        next_cursor = (
            encode_cursor(items[-1].occurred_at, items[-1].id) if len(rows) > limit else None
        )
        return NotificationPage(items=items, next_cursor=next_cursor)

    def summary(self, user_id: str) -> UnreadSummary:
        since = self._since(self._clock())
        with self._unit_of_work() as repositories:
            modules = repositories.notifications.unread_by_module(user_id, since)
        return UnreadSummary(
            unread_count=sum(module.unread_count for module in modules), modules=modules
        )

    def unread_items(self, user_id: str, module: str) -> UnreadItems:
        since = self._since(self._clock())
        with self._unit_of_work() as repositories:
            item_ids = repositories.notifications.unread_items(
                user_id, module, since, UNREAD_ITEMS_LIMIT + 1
            )
        return UnreadItems(
            module=module,
            item_ids=item_ids[:UNREAD_ITEMS_LIMIT],
            has_more=len(item_ids) > UNREAD_ITEMS_LIMIT,
        )

    def mark_by_ids(self, user_id: str, notification_ids: Sequence[uuid.UUID]) -> int:
        """Marca os avisos tocados; devolve o contador ja atualizado."""

        return self._mark(user_id, notification_ids=list(dict.fromkeys(notification_ids)))

    def mark_by_items(self, user_id: str, module: str, item_ids: Sequence[str]) -> int:
        """Marca todos os nao lidos dos itens abertos na tela do modulo (D11)."""

        return self._mark(user_id, module=module, item_ids=list(dict.fromkeys(item_ids)))

    def mark_all(self, user_id: str) -> int:
        """Marca todos os nao lidos de quem pede, de todos os modulos."""

        return self._mark(user_id)

    def _mark(self, user_id: str, **filters: object) -> int:
        now = self._clock()
        since = self._since(now)
        with self._unit_of_work() as repositories:
            repositories.notifications.mark_read(user_id, since, now, **filters)  # type: ignore[arg-type]
            return repositories.notifications.unread_count(user_id, since)
