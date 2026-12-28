"""Quem fixa e desafixa mensagens e a recusa de quem nao pode (SPEC-034, T016).

Cenarios 1.1, 1.2, 1.3 e 1.6; DEC-008 q2, T21 e ADR-063 (pesquisa R2). No canal manual,
o dono fixa mesmo sem `chat.channels.manage` (ADR-063, item 4; T024).
"""

from __future__ import annotations

import itertools

import pytest

from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    ParticipantRole,
    ViewerContext,
    build_viewer,
)
from chat_api.domain.saved_messages import PinRefusal, can_pin_messages, pin_refusal

GENERAL = ConversationShape(type=ConversationType.CHANNEL, channel_kind=ChannelKind.GENERAL)
PROPERTY = ConversationShape(
    type=ConversationType.CHANNEL, channel_kind=ChannelKind.PROPERTY, property_id="p-1"
)
MANUAL = ConversationShape(
    type=ConversationType.CHANNEL, channel_kind=ChannelKind.MANUAL, name="Avisos"
)
GROUP = ConversationShape(type=ConversationType.GROUP, name="Turno")
DIRECT = ConversationShape(type=ConversationType.DIRECT, direct_key="u-1:u-2")
SHAPES = {
    "geral": GENERAL,
    "propriedade": PROPERTY,
    "manual": MANUAL,
    "grupo": GROUP,
    "1-pra-1": DIRECT,
}


def _context(**overrides: object) -> ViewerContext:
    values: dict[str, object] = {
        "role": ParticipantRole.MEMBER,
        "participant_can_publish": False,
        "has_general_channel_publish": False,
        "has_channels_manage": False,
    }
    values.update(overrides)
    return ViewerContext(**values)  # type: ignore[arg-type]


CONTEXTS = [
    ViewerContext(
        role=role,
        participant_can_publish=can_publish,
        has_general_channel_publish=general,
        has_channels_manage=manage,
        counterpart_inactive=counterpart_inactive,
        property_inactive=property_inactive,
    )
    for role, can_publish, general, manage, counterpart_inactive, property_inactive in (
        itertools.product(
            list(ParticipantRole), [False, True], [False, True], [False, True], [False, True],
            [False, True],
        )
    )
]


def test_cenario_1_1_dono_do_grupo_fixa() -> None:
    owner = _context(role=ParticipantRole.OWNER)

    assert can_pin_messages(GROUP, owner) is True
    assert pin_refusal(GROUP, owner) is None


def test_cenario_1_3_membro_do_grupo_recebe_409() -> None:
    member = _context()

    assert can_pin_messages(GROUP, member) is False
    assert pin_refusal(GROUP, member) is PinRefusal.NOT_ALLOWED
    # A permissao de gerenciar canais nao vale no grupo.
    manager = _context(has_channels_manage=True)
    assert pin_refusal(GROUP, manager) is PinRefusal.NOT_ALLOWED


@pytest.mark.parametrize("shape", [GENERAL, PROPERTY, MANUAL], ids=["geral", "prop", "manual"])
def test_cenario_1_2_canal_com_a_permissao_fixa(shape: ConversationShape) -> None:
    manager = _context(has_channels_manage=True)

    assert can_pin_messages(shape, manager) is True
    assert pin_refusal(shape, manager) is None


@pytest.mark.parametrize("shape", [GENERAL, PROPERTY, MANUAL], ids=["geral", "prop", "manual"])
def test_cenario_1_3_canal_sem_a_permissao_recebe_403(shape: ConversationShape) -> None:
    for context in (_context(), _context(participant_can_publish=True)):
        assert can_pin_messages(shape, context) is False
        assert pin_refusal(shape, context) is PinRefusal.MISSING_PERMISSION


def test_canal_manual_dono_fixa_sem_a_permissao() -> None:
    # ADR-063, item 4: o dono ja gerencia o proprio canal (ADR-042, item 4).
    for owner in (
        _context(role=ParticipantRole.OWNER),
        _context(role=ParticipantRole.OWNER, has_channels_manage=True),
    ):
        assert can_pin_messages(MANUAL, owner) is True
        assert pin_refusal(MANUAL, owner) is None


@pytest.mark.parametrize("shape", [GENERAL, PROPERTY], ids=["geral", "prop"])
def test_canais_automaticos_o_papel_de_dono_nao_fixa(shape: ConversationShape) -> None:
    # Os canais automaticos nao tem dono (ADR-042, item 1): so a permissao vale.
    owner = _context(role=ParticipantRole.OWNER)

    assert can_pin_messages(shape, owner) is False
    assert pin_refusal(shape, owner) is PinRefusal.MISSING_PERMISSION


def test_cenario_1_6_conversa_1_pra_1_os_dois_fixam() -> None:
    for role in ParticipantRole:
        context = _context(role=role)
        assert can_pin_messages(DIRECT, context) is True
        assert pin_refusal(DIRECT, context) is None


def test_conversa_so_leitura_ninguem_fixa() -> None:
    inactive_colleague = _context(counterpart_inactive=True)
    assert can_pin_messages(DIRECT, inactive_colleague) is False
    assert pin_refusal(DIRECT, inactive_colleague) is PinRefusal.NOT_ALLOWED

    inactive_property = _context(has_channels_manage=True, property_inactive=True)
    assert can_pin_messages(PROPERTY, inactive_property) is False
    assert pin_refusal(PROPERTY, inactive_property) is PinRefusal.NOT_ALLOWED


def test_canal_so_leitura_sem_a_permissao_responde_primeiro_403() -> None:
    # Decisao da Fase 2: a permissao vem antes da regra da conversa, como no envio.
    context = _context(property_inactive=True)

    assert pin_refusal(PROPERTY, context) is PinRefusal.MISSING_PERMISSION


@pytest.mark.parametrize("shape_name", list(SHAPES))
def test_recusa_ausente_exatamente_quando_viewer_can_pin_messages(shape_name: str) -> None:
    shape = SHAPES[shape_name]
    for context in CONTEXTS:
        allowed = build_viewer(shape, context).can_pin_messages
        assert allowed == can_pin_messages(shape, context), (shape_name, context)
        assert (pin_refusal(shape, context) is None) == allowed, (shape_name, context)
        # O 403 so sai no canal, e so sem a permissao.
        if pin_refusal(shape, context) is PinRefusal.MISSING_PERMISSION:
            assert shape.type is ConversationType.CHANNEL
            assert not context.has_channels_manage
        # No canal manual, quem e dono sempre fixa.
        if shape is MANUAL and context.role is ParticipantRole.OWNER:
            assert allowed
