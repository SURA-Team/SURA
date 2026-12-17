"""Regras puras da conversa: forma, nome, chave do par, `viewer` e `readOnly` (T011)."""

from __future__ import annotations

import pytest
from chat_moderation import requires_moderation

from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    InvalidConversationError,
    InvalidConversationNameError,
    ParticipantRole,
    PublishRestriction,
    SameParticipantDirectConversationError,
    ViewerContext,
    build_viewer,
    direct_key,
    is_read_only,
    normalize_name,
)
from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.restricted_profile import ChatPermissionFlags

GENERAL = ConversationShape(ConversationType.CHANNEL, ChannelKind.GENERAL)
PROPERTY = ConversationShape(ConversationType.CHANNEL, ChannelKind.PROPERTY, property_id="p-1")
MANUAL = ConversationShape(ConversationType.CHANNEL, ChannelKind.MANUAL, name="Gerentes")
GROUP = ConversationShape(ConversationType.GROUP, name="Turno da noite")
DIRECT = ConversationShape(ConversationType.DIRECT, direct_key="u-1:u-2")


def _context(**overrides: object) -> ViewerContext:
    values: dict[str, object] = {
        "role": ParticipantRole.MEMBER,
        "participant_can_publish": False,
        "has_general_channel_publish": False,
        "has_channels_manage": False,
    }
    values.update(overrides)
    return ViewerContext(**values)  # type: ignore[arg-type]


# Nome


def test_nome_perde_os_espacos_das_pontas() -> None:
    assert normalize_name("  Turno da noite  ") == "Turno da noite"


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
def test_nome_vazio_so_espacos_ou_longo_e_recusado(name: str) -> None:
    with pytest.raises(InvalidConversationNameError):
        normalize_name(name)


def test_nome_com_80_caracteres_e_aceito() -> None:
    assert normalize_name("x" * 80) == "x" * 80


# Chave do par


def test_chave_do_par_nao_depende_de_quem_abre() -> None:
    assert direct_key("u-2", "u-1") == direct_key("u-1", "u-2") == "u-1:u-2"


def test_conversa_consigo_mesmo_e_recusada() -> None:
    with pytest.raises(SameParticipantDirectConversationError):
        direct_key("u-1", "u-1")


# Forma


@pytest.mark.parametrize(
    "kwargs",
    [
        {"type": ConversationType.DIRECT},
        {"type": ConversationType.DIRECT, "direct_key": "a:b", "name": "x"},
        {"type": ConversationType.GROUP},
        {"type": ConversationType.GROUP, "name": "x", "property_id": "p-1"},
        {"type": ConversationType.CHANNEL},
        {"type": ConversationType.CHANNEL, "channel_kind": ChannelKind.GENERAL, "name": "x"},
        {"type": ConversationType.CHANNEL, "channel_kind": ChannelKind.PROPERTY},
        {"type": ConversationType.CHANNEL, "channel_kind": ChannelKind.MANUAL},
    ],
)
def test_forma_incoerente_e_recusada(kwargs: dict[str, object]) -> None:
    with pytest.raises(InvalidConversationError):
        ConversationShape(**kwargs)  # type: ignore[arg-type]


def test_nome_com_espacos_nas_pontas_nao_e_gravado() -> None:
    with pytest.raises(InvalidConversationNameError):
        ConversationShape(ConversationType.GROUP, name=" Turno ")


def test_canais_automaticos_e_conversas_gerenciadas() -> None:
    assert GENERAL.is_automatic_channel and PROPERTY.is_automatic_channel
    assert not MANUAL.is_automatic_channel
    assert GROUP.is_managed and MANUAL.is_managed
    assert not (GENERAL.is_managed or PROPERTY.is_managed or DIRECT.is_managed)


# canPublish


def test_canal_geral_publica_so_com_a_permissao() -> None:
    assert build_viewer(GENERAL, _context()).can_publish is False
    assert build_viewer(GENERAL, _context(has_general_channel_publish=True)).can_publish is True


def test_canal_da_propriedade_todo_lotado_publica() -> None:
    # FR-007a e cenario 2.8: sem permissao nenhuma.
    assert build_viewer(PROPERTY, _context()).can_publish is True


def test_canal_manual_publica_o_dono_e_quem_foi_liberado() -> None:
    assert build_viewer(MANUAL, _context()).can_publish is False
    assert build_viewer(MANUAL, _context(participant_can_publish=True)).can_publish is True
    assert build_viewer(MANUAL, _context(role=ParticipantRole.OWNER)).can_publish is True
    # A permissao do canal geral nao vale no manual.
    assert build_viewer(MANUAL, _context(has_general_channel_publish=True)).can_publish is False


def test_grupo_e_conversa_1_pra_1_todos_publicam() -> None:
    assert build_viewer(GROUP, _context()).can_publish is True
    assert build_viewer(DIRECT, _context()).can_publish is True


def test_conversa_so_leitura_nunca_publica() -> None:
    assert build_viewer(DIRECT, _context(counterpart_inactive=True)).can_publish is False
    assert build_viewer(PROPERTY, _context(property_inactive=True)).can_publish is False


# canManageParticipants e canLeave


def test_dono_gerencia_grupo_e_canal_manual() -> None:
    owner = _context(role=ParticipantRole.OWNER)
    assert build_viewer(GROUP, owner).can_manage_participants is True
    assert build_viewer(MANUAL, owner).can_manage_participants is True


def test_permissao_de_gerenciar_vale_so_no_canal_manual() -> None:
    manager = _context(has_channels_manage=True)
    assert build_viewer(MANUAL, manager).can_manage_participants is True
    assert build_viewer(GROUP, manager).can_manage_participants is False
    assert build_viewer(GENERAL, manager).can_manage_participants is False


def test_ninguem_gerencia_canal_automatico_nem_1_pra_1() -> None:
    owner = _context(role=ParticipantRole.OWNER, has_channels_manage=True)
    for shape in (GENERAL, PROPERTY, DIRECT):
        assert build_viewer(shape, owner).can_manage_participants is False


def test_saida_so_em_grupo_e_canal_manual() -> None:
    assert build_viewer(GROUP, _context()).can_leave is True
    assert build_viewer(MANUAL, _context()).can_leave is True
    for shape in (GENERAL, PROPERTY, DIRECT):
        assert build_viewer(shape, _context()).can_leave is False


# readOnly


def test_so_leitura() -> None:
    assert is_read_only(DIRECT, _context(counterpart_inactive=True)) is True
    assert is_read_only(DIRECT, _context()) is False
    assert is_read_only(PROPERTY, _context(property_inactive=True)) is True
    # O motivo de uma conversa nao vale em outra.
    assert is_read_only(GROUP, _context(counterpart_inactive=True, property_inactive=True)) is False
    assert is_read_only(GENERAL, _context(property_inactive=True)) is False


# `viewer` com o perfil restrito e o estado da solicitacao (SPEC-023, T016).

COMUM = ChatPermissionFlags(restricted=False, can_contact_restricted=False)
LIDERANCA = ChatPermissionFlags(restricted=False, can_contact_restricted=True)
RESTRITA = ChatPermissionFlags(restricted=True, can_contact_restricted=False)


def test_colega_restrito_fecha_a_conversa_para_quem_nao_tem_a_permissao() -> None:
    viewer = build_viewer(DIRECT, _context(counterpart_permissions=RESTRITA))

    assert viewer.can_publish is False
    assert viewer.publish_restriction is PublishRestriction.RESTRICTED_COUNTERPART
    assert viewer.can_authorize_continuation is False


def test_com_a_permissao_ou_com_autorizacao_escreve() -> None:
    with_contact = build_viewer(
        DIRECT, _context(viewer_permissions=LIDERANCA, counterpart_permissions=RESTRITA)
    )
    authorized = build_viewer(
        DIRECT,
        _context(counterpart_permissions=RESTRITA, counterpart_authorized_continuation=True),
    )

    for viewer in (with_contact, authorized):
        assert viewer.can_publish is True
        assert viewer.publish_restriction is None


def test_colega_deixa_de_ser_restrito_e_a_regra_deixa_de_valer() -> None:
    viewer = build_viewer(DIRECT, _context(counterpart_permissions=COMUM))

    assert viewer.can_publish is True
    assert viewer.publish_restriction is None


def test_so_a_pessoa_restrita_pode_autorizar() -> None:
    restrita = build_viewer(DIRECT, _context(viewer_permissions=RESTRITA))
    ja_autorizou = build_viewer(
        DIRECT, _context(viewer_permissions=RESTRITA, viewer_authorized_continuation=True)
    )
    outro_lado_com_permissao = build_viewer(
        DIRECT, _context(viewer_permissions=RESTRITA, counterpart_permissions=LIDERANCA)
    )

    assert restrita.can_authorize_continuation is True
    assert ja_autorizou.can_authorize_continuation is False
    assert outro_lado_com_permissao.can_authorize_continuation is False


def test_perfil_restrito_nao_vale_fora_da_conversa_1_pra_1() -> None:
    for shape in (GROUP, GENERAL, PROPERTY):
        viewer = build_viewer(
            shape,
            _context(
                counterpart_permissions=RESTRITA,
                viewer_permissions=RESTRITA,
                has_general_channel_publish=True,
            ),
        )
        assert viewer.publish_restriction is None
        assert viewer.can_authorize_continuation is False


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (None, None),
        (RequestStatus.ACCEPTED, None),
        (RequestStatus.PENDING, RequestStatus.PENDING),
        (RequestStatus.ARCHIVED, RequestStatus.ARCHIVED),
        (RequestStatus.DELETED, RequestStatus.DELETED),
    ],
)
def test_request_status_so_fora_de_accepted(
    status: RequestStatus | None, expected: RequestStatus | None
) -> None:
    assert build_viewer(DIRECT, _context(request_status=status)).request_status is expected


def test_request_status_ausente_em_grupo() -> None:
    assert build_viewer(GROUP, _context(request_status=RequestStatus.PENDING)).request_status is None


# canModerateMessages (SPEC-031, T063; pesquisa R4; ADR-063, item 2). Espera a T068.
#
# `has_messages_moderate` e a permissao `chat.messages.moderate` de quem consulta, ao lado
# de `has_channels_manage`.


def _moderator(**overrides: object) -> ViewerContext:
    return _context(has_messages_moderate=True, **overrides)


@requires_moderation
def test_cenario_3_1_dono_modera_grupo_e_canal_manual() -> None:
    owner = _context(role=ParticipantRole.OWNER, has_messages_moderate=False)
    assert build_viewer(GROUP, owner).can_moderate_messages is True
    assert build_viewer(MANUAL, owner).can_moderate_messages is True


@requires_moderation
def test_cenario_3_2_permissao_de_moderar_vale_em_grupo_e_em_todo_canal() -> None:
    for shape in (GROUP, MANUAL, GENERAL, PROPERTY):
        assert build_viewer(shape, _moderator()).can_moderate_messages is True


@requires_moderation
def test_cenario_3_3_participante_comum_nao_modera() -> None:
    member = _context(has_messages_moderate=False)
    for shape in (GROUP, MANUAL, GENERAL, PROPERTY, DIRECT):
        assert build_viewer(shape, member).can_moderate_messages is False


@requires_moderation
def test_canais_automaticos_nao_tem_dono_que_modere() -> None:
    # Canal geral e canal da propriedade: so quem tem a permissao (ADR-063, item 2).
    owner = _context(role=ParticipantRole.OWNER, has_messages_moderate=False)
    assert build_viewer(GENERAL, owner).can_moderate_messages is False
    assert build_viewer(PROPERTY, owner).can_moderate_messages is False


@requires_moderation
def test_cenario_3_4_ninguem_modera_a_conversa_1_pra_1() -> None:
    for context in (_moderator(), _moderator(role=ParticipantRole.OWNER)):
        assert build_viewer(DIRECT, context).can_moderate_messages is False


@requires_moderation
def test_outras_permissoes_nao_valem_como_moderacao() -> None:
    # `chat.channels.manage` nao e moderacao (ADR-063, item 1), nem publicar no geral.
    others = _context(
        has_messages_moderate=False, has_channels_manage=True, has_general_channel_publish=True
    )
    for shape in (GROUP, MANUAL, GENERAL, PROPERTY):
        assert build_viewer(shape, others).can_moderate_messages is False


@requires_moderation
def test_moderacao_nao_depende_de_poder_escrever() -> None:
    # O modelo de dados (Campos calculados) deriva o campo so do tipo, do dono e da
    # permissao: nao depende de `canPublish` nem da conversa so leitura.
    assert build_viewer(MANUAL, _moderator(participant_can_publish=False)).can_publish is False
    assert build_viewer(MANUAL, _moderator()).can_moderate_messages is True
    assert build_viewer(PROPERTY, _moderator(property_inactive=True)).can_moderate_messages is True
