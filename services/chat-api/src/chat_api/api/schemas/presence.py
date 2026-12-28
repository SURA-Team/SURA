"""Evento `presence.updated` do Contrato WebSocket do Chat (SPEC-027).

`occurredAt` e a hora do envio, e nao a da mudanca (decisao D6): o evento nao diz quando
o colega entrou nem saiu (FR-002).
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

PRESENCE_UPDATED = "presence.updated"


def presence_updated_event(presences: Mapping[str, str]) -> dict[str, Any]:
    """Uma lista `{userId, status}`; quem chama manda de 1 a 100 itens."""

    return {
        "type": PRESENCE_UPDATED,
        "eventId": str(uuid.uuid4()),
        "occurredAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "data": {
            "presences": [
                {"userId": user_id, "status": status}
                for user_id, status in presences.items()
            ]
        },
    }
