"""Regras de quem reage e da contagem (SPEC-030, T014; pesquisa R1; plano, N1 e N12).

"Uma por pessoa", a troca e a repeticao sem mudanca sao garantidas pelo banco e pelo
caso de uso e ficam no teste de integracao (T017); a mensagem excluida e a de antes da
entrada, tambem (404 de `readable_message`). Aqui ficam as regras puras: quem reage pela
conversa e a ordem da contagem.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from chat_api.application.reaction_service import summaries
from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    ParticipantRole,
    ViewerContext,
)
from chat_api.domain.reaction import ReactionCount, order_counts, reaction_allowed
from chat_api.domain.restricted_profile import ChatPermissionFlags

GENERAL = ConversationShape(type=ConversationType.CHANNEL, channel_kind=ChannelKind.GENERAL)
MANUAL = ConversationShape(
    type=ConversationType.CHANNEL, channel_kind=ChannelKind.MANUAL, name="Avisos"
)
PROPERTY = ConversationShape(
    type=ConversationType.CHANNEL, channel_kind=ChannelKind.PROPERTY, property_id="p-1"
)
DIRECT = ConversationShape(type=ConversationType.DIRECT, direct_key="u-1:u-2")
GROUP = ConversationShape(type=ConversationType.GROUP, name="Grupo")
RESTRICTED = ChatPermissionFlags(restricted=True, can_contact_restricted=False)
CONTACT = ChatPermissionFlags(restricted=False, can_contact_restricted=True)


def _context(**changes: object) -> ViewerContext:
    base: dict[str, object] = {
        "role": ParticipantRole.MEMBER,
        "participant_can_publish": False,
        "has_general_channel_publish": False,
        "has_channels_manage": False,
    }
    base.update(changes)
    return ViewerContext(**base)  # type: ignore[arg-type]


def test_cenario_1_4_quem_so_le_o_canal_geral_reage() -> None:
    assert reaction_allowed(GENERAL, _context(), reactor_active=True)


def test_quem_nao_publica_no_canal_manual_reage() -> None:
    assert reaction_allowed(MANUAL, _context(), reactor_active=True)


def test_grupo_e_1_pra_1_aceitam() -> None:
    assert reaction_allowed(GROUP, _context(), reactor_active=True)
    assert reaction_allowed(DIRECT, _context(), reactor_active=True)


def test_conversa_so_leitura_recusa() -> None:
    assert not reaction_allowed(DIRECT, _context(counterpart_inactive=True), reactor_active=True)
    assert not reaction_allowed(
        PROPERTY, _context(property_inactive=True), reactor_active=True
    )


def test_1_pra_1_com_restricao_de_perfil_recusa() -> None:
    fechada = _context(counterpart_permissions=RESTRICTED)
    assert not reaction_allowed(DIRECT, fechada, reactor_active=True)


def test_1_pra_1_com_restricao_mas_com_permissao_de_contato_aceita() -> None:
    aberta = _context(counterpart_permissions=RESTRICTED, viewer_permissions=CONTACT)
    assert reaction_allowed(DIRECT, aberta, reactor_active=True)


def test_1_pra_1_com_continuacao_autorizada_aceita() -> None:
    autorizada = _context(
        counterpart_permissions=RESTRICTED, counterpart_authorized_continuation=True
    )
    assert reaction_allowed(DIRECT, autorizada, reactor_active=True)


def test_colaborador_que_nao_esta_ativo_no_chat_recusa() -> None:
    assert not reaction_allowed(GROUP, _context(), reactor_active=False)


AT = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def test_contagem_da_mais_usada_e_em_empate_da_mais_antiga() -> None:
    counts = [
        ReactionCount("b", 1, AT + timedelta(seconds=2)),
        ReactionCount("a", 3, AT + timedelta(seconds=5)),
        ReactionCount("c", 1, AT + timedelta(seconds=1)),
    ]
    assert [c.emoji for c in order_counts(counts)] == ["a", "c", "b"]


def test_reacted_by_me_so_no_emoji_da_pessoa() -> None:
    counts = [ReactionCount("a", 2, AT), ReactionCount("b", 1, AT + timedelta(seconds=1))]
    views = summaries(counts, "b")
    assert [(v.emoji, v.count, v.reacted_by_me) for v in views] == [
        ("a", 2, False),
        ("b", 1, True),
    ]
