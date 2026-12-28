"""O envio usa a mesma decisao de `viewer.canPublish` em todos os tipos de conversa
(SPEC-024, T049; pesquisa R11): geral, propriedade, manual, grupo, 1 pra 1 e so leitura."""

from __future__ import annotations

import itertools

import pytest

from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    ParticipantRole,
    SendRefusal,
    ViewerContext,
    build_viewer,
    send_refusal,
)
from chat_api.domain.restricted_profile import ChatPermissionFlags

SHAPES = {
    "geral": ConversationShape(type=ConversationType.CHANNEL, channel_kind=ChannelKind.GENERAL),
    "propriedade": ConversationShape(
        type=ConversationType.CHANNEL, channel_kind=ChannelKind.PROPERTY, property_id="p-1"
    ),
    "manual": ConversationShape(
        type=ConversationType.CHANNEL, channel_kind=ChannelKind.MANUAL, name="Avisos"
    ),
    "grupo": ConversationShape(type=ConversationType.GROUP, name="Turno"),
    "1-pra-1": ConversationShape(type=ConversationType.DIRECT, direct_key="u-1:u-2"),
}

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


@pytest.mark.parametrize("shape_name", list(SHAPES))
def test_envio_aceito_exatamente_quando_viewer_can_publish(shape_name: str) -> None:
    shape = SHAPES[shape_name]
    for context in CONTEXTS:
        accepted = send_refusal(shape, context, sender_active=True) is None
        assert accepted == build_viewer(shape, context).can_publish, (shape_name, context)


@pytest.mark.parametrize("shape_name", list(SHAPES))
def test_colaborador_inativo_no_chat_nunca_envia(shape_name: str) -> None:
    for context in CONTEXTS:
        assert send_refusal(SHAPES[shape_name], context, sender_active=False) is not None


def test_canal_geral_sem_permissao_e_403_e_os_demais_sao_409() -> None:
    member = ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=False,
        has_channels_manage=False,
    )
    assert send_refusal(SHAPES["geral"], member, sender_active=True) is (
        SendRefusal.MISSING_PERMISSION
    )
    assert send_refusal(SHAPES["manual"], member, sender_active=True) is SendRefusal.NOT_ALLOWED
    read_only_direct = ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=True,
        has_channels_manage=False,
        counterpart_inactive=True,
    )
    assert send_refusal(SHAPES["1-pra-1"], read_only_direct, sender_active=True) is (
        SendRefusal.NOT_ALLOWED
    )
    inactive_property = ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=False,
        has_channels_manage=False,
        property_inactive=True,
    )
    assert send_refusal(SHAPES["propriedade"], inactive_property, sender_active=True) is (
        SendRefusal.NOT_ALLOWED
    )


# Perfil restrito (SPEC-023, T016; pesquisa R7).

COMUM = ChatPermissionFlags(restricted=False, can_contact_restricted=False)
LIDERANCA = ChatPermissionFlags(restricted=False, can_contact_restricted=True)
RESTRITA = ChatPermissionFlags(restricted=True, can_contact_restricted=False)

RESTRICTED_CONTEXTS = [
    ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=False,
        has_channels_manage=False,
        counterpart_inactive=inactive,
        viewer_permissions=viewer,
        counterpart_permissions=counterpart,
        counterpart_authorized_continuation=authorized,
    )
    for inactive, viewer, counterpart, authorized in itertools.product(
        [False, True], [COMUM, LIDERANCA, RESTRITA], [COMUM, LIDERANCA, RESTRITA], [False, True]
    )
]


@pytest.mark.parametrize("shape_name", list(SHAPES))
def test_envio_com_perfil_restrito_segue_viewer_can_publish(shape_name: str) -> None:
    shape = SHAPES[shape_name]
    for context in RESTRICTED_CONTEXTS:
        accepted = send_refusal(shape, context, sender_active=True) is None
        assert accepted == build_viewer(shape, context).can_publish, (shape_name, context)


def test_colega_restrito_sem_permissao_e_403() -> None:
    context = ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=False,
        has_channels_manage=False,
        counterpart_permissions=RESTRITA,
    )

    assert send_refusal(SHAPES["1-pra-1"], context, sender_active=True) is (
        SendRefusal.RESTRICTED_COUNTERPART
    )


def test_so_leitura_prevalece_sobre_o_perfil_restrito() -> None:
    context = ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=False,
        has_channels_manage=False,
        counterpart_inactive=True,
        counterpart_permissions=RESTRITA,
    )

    assert send_refusal(SHAPES["1-pra-1"], context, sender_active=True) is (
        SendRefusal.NOT_ALLOWED
    )


def test_perfil_restrito_nao_vale_em_grupo_nem_canal() -> None:
    context = ViewerContext(
        role=ParticipantRole.MEMBER,
        participant_can_publish=False,
        has_general_channel_publish=True,
        has_channels_manage=False,
        counterpart_permissions=RESTRITA,
    )

    for shape_name in ("geral", "propriedade", "grupo"):
        assert send_refusal(SHAPES[shape_name], context, sender_active=True) is None
