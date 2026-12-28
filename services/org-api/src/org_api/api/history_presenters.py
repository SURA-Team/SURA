"""Conversao do historico para `HistoryEntry` e `HistoryPage` do contrato (SPEC-012)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC
from typing import Any

from org_api.application.pagination import PagedResult
from org_api.domain.history import HistoryEntry


def present_history_entry(entry: HistoryEntry) -> dict[str, Any]:
    """`origin` so existe no efeito automatico de outra operacao; `reason` sai sempre."""

    body: dict[str, Any] = {
        "id": entry.entry_id,
        "occurredAt": entry.occurred_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "action": entry.action.value,
        "actor": {"id": entry.actor.id, "name": entry.actor.name},
        "changes": [change.to_dict() for change in entry.changes],
        "reason": entry.reason,
    }
    if entry.origin is not None:
        body["origin"] = entry.origin.value

    return body


def present_history_entries(entries: Iterable[HistoryEntry]) -> list[dict[str, Any]]:
    return [present_history_entry(entry) for entry in entries]


def present_history_page(result: PagedResult[HistoryEntry]) -> dict[str, Any]:
    """Monta `data` das quatro consultas, com `items` e `pagination`."""

    return {
        "items": present_history_entries(result.items),
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }
