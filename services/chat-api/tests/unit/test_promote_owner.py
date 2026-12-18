"""Promocao do novo dono (FR-010b; revisao do PR SURA#159).

Se a promocao nao atingir o periodo vigente do sucessor, a transacao e desfeita, em vez
de gravar o grupo sem dono.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from chat_api.application.errors import OwnerPromotionFailedError
from chat_api.application.member_sync_service import promote_owner
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)

AT = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


class Conversas:
    def __init__(self, atinge: bool) -> None:
        self.atinge = atinge
        self.chamadas: list[tuple[str, str, ParticipantRole | None, bool | None]] = []

    def update_current_participation(
        self,
        conversation_id: str,
        user_id: str,
        *,
        role: ParticipantRole | None = None,
        can_publish: bool | None = None,
    ) -> bool:
        self.chamadas.append((conversation_id, user_id, role, can_publish))
        return self.atinge


def _conversa(shape: ConversationShape) -> Conversation:
    return Conversation("c-1", shape, "dono", AT, AT)


def test_no_grupo_promove_sem_mexer_na_publicacao() -> None:
    conversas = Conversas(atinge=True)

    promote_owner(conversas, _conversa(ConversationShape(ConversationType.GROUP, name="Turno")), "u-b")  # type: ignore[arg-type]

    assert conversas.chamadas == [("c-1", "u-b", ParticipantRole.OWNER, None)]


def test_no_canal_manual_o_novo_dono_passa_a_publicar() -> None:
    conversas = Conversas(atinge=True)
    canal = ConversationShape(ConversationType.CHANNEL, ChannelKind.MANUAL, name="Avisos")

    promote_owner(conversas, _conversa(canal), "u-b")  # type: ignore[arg-type]

    assert conversas.chamadas == [("c-1", "u-b", ParticipantRole.OWNER, True)]


def test_promocao_que_nao_atinge_ninguem_desfaz_a_transacao() -> None:
    conversas = Conversas(atinge=False)

    with pytest.raises(OwnerPromotionFailedError):
        promote_owner(conversas, _conversa(ConversationShape(ConversationType.GROUP, name="Turno")), "u-b")  # type: ignore[arg-type]
