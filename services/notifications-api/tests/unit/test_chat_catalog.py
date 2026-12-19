"""Tipos de aviso do Chat no catalogo (SPEC-028, T031; decisoes D6 a D8; pesquisa R5).

Os textos dos CHAT 28.03 e 28.04, da tabela de R5: mensagem comum, mencao, @todos e
solicitacao. O push le so `conversationType` e `conversationName`; nenhum texto de
mensagem existe no catalogo, porque o evento do Chat nao o traz (cenarios 2.1, 2.2, 3.3,
3.4 e 4.1; SC-002). Na central, o titulo e o resumo repetem o push.
"""

from __future__ import annotations

from types import MappingProxyType

import pytest

from notifications_api.domain.catalog import (
    CATALOG,
    CHAT_EVERYONE_MENTION,
    CHAT_MENTION,
    CHAT_MESSAGE,
    CHAT_REQUEST,
    SCREEN_CONVERSATION,
    SOUND_ALWAYS,
    SOUND_FIRST_OF_GROUP,
    GroupContext,
    InvalidParamsError,
    PushText,
)

SENDER = "Ana Souza"
GROUP = {"conversationType": "group", "conversationName": "Recepção"}
CHANNEL = {"conversationType": "channel", "conversationName": "Rede Andrade — Geral"}
DIRECT = {"conversationType": "direct"}
CHAT_TYPES = (CHAT_MESSAGE, CHAT_MENTION, CHAT_EVERYONE_MENTION, CHAT_REQUEST)


def _grouped(entry_type: str, count: int, params: dict[str, str], actor: str | None = SENDER):
    entry = CATALOG.get(entry_type)
    return entry.push_grouped(
        GroupContext(count, {entry_type: count}, actor, entry.push_view(params))
    )


def test_os_quatro_tipos_do_chat_estao_no_catalogo() -> None:
    for notification_type in CHAT_TYPES:
        assert CATALOG.get(notification_type).module == "chat"
    assert CATALOG.get(CHAT_MESSAGE).in_center is False
    assert all(CATALOG.get(t).in_center for t in CHAT_TYPES[1:])


def test_params_e_som_de_cada_tipo() -> None:
    for notification_type in CHAT_TYPES[:3]:
        entry = CATALOG.get(notification_type)
        assert entry.required_params == {"conversationType"}
        assert entry.optional_params == {"conversationName"}
        assert entry.push_params == {"conversationType", "conversationName"}
    request = CATALOG.get(CHAT_REQUEST)
    assert request.allowed_params == frozenset()
    assert CATALOG.get(CHAT_MESSAGE).sound == SOUND_FIRST_OF_GROUP
    assert {CATALOG.get(t).sound for t in CHAT_TYPES[1:]} == {SOUND_ALWAYS}


def test_tipo_de_conversa_fora_da_lista_e_recusado() -> None:
    with pytest.raises(InvalidParamsError) as exc_info:
        CATALOG.get(CHAT_MESSAGE).validate_params({"conversationType": "outro"})
    assert exc_info.value.param == "conversationType"
    assert exc_info.value.reason == "invalid_format"


@pytest.mark.parametrize("notification_type", CHAT_TYPES)
def test_toque_abre_a_conversa(notification_type: str) -> None:
    target = CATALOG.get(notification_type).target("conversa-1", GROUP)
    assert target.screen == SCREEN_CONVERSATION
    assert dict(target.params) == {"conversationId": "conversa-1"}


# chat.message (CHAT 28.03)


def test_mensagem_1_pra_1() -> None:
    entry = CATALOG.get(CHAT_MESSAGE)
    assert entry.render_push(DIRECT, SENDER) == PushText(SENDER, "Nova mensagem")
    assert _grouped(CHAT_MESSAGE, 3, DIRECT) == PushText(SENDER, "3 novas mensagens")


def test_mensagem_de_grupo_ou_canal_com_uma_nao_lida() -> None:
    entry = CATALOG.get(CHAT_MESSAGE)
    assert entry.render_push(GROUP, SENDER) == PushText(
        "Ana Souza em Recepção", "Nova mensagem"
    )
    assert entry.render_push(CHANNEL, SENDER) == PushText(
        "Ana Souza em Rede Andrade — Geral", "Nova mensagem"
    )


def test_mensagem_de_grupo_com_varias_nao_lidas_mostra_o_nome_da_conversa() -> None:
    # D8: o texto agrupado le o nome da conversa nos `params`.
    assert _grouped(CHAT_MESSAGE, 4, GROUP) == PushText("Recepção", "4 novas mensagens")


def test_mensagem_sem_o_nome_da_conversa_fica_com_o_remetente() -> None:
    without_name = {"conversationType": "channel"}
    assert CATALOG.get(CHAT_MESSAGE).render_push(without_name, SENDER) == PushText(
        SENDER, "Nova mensagem"
    )
    assert _grouped(CHAT_MESSAGE, 2, without_name) == PushText(SENDER, "2 novas mensagens")


# chat.mention e chat.everyoneMention (CHAT 28.04)


def test_mencao() -> None:
    entry = CATALOG.get(CHAT_MENTION)
    assert entry.render_push(GROUP, SENDER) == PushText(
        "Ana Souza mencionou você", "em Recepção"
    )
    assert entry.render_push(DIRECT, SENDER) == PushText(
        "Ana Souza mencionou você", "Nova mensagem"
    )
    assert _grouped(CHAT_MENTION, 1, GROUP) == entry.render_push(GROUP, SENDER)


def test_todos() -> None:
    entry = CATALOG.get(CHAT_EVERYONE_MENTION)
    assert entry.render_push(GROUP, SENDER) == PushText(
        "Ana Souza em Recepção", "@todos · Nova mensagem"
    )
    assert _grouped(CHAT_EVERYONE_MENTION, 1, GROUP) == entry.render_push(GROUP, SENDER)


# chat.request (SPEC-023, R11)


def test_solicitacao() -> None:
    entry = CATALOG.get(CHAT_REQUEST)
    assert entry.render_push({}, SENDER) == PushText(
        "Nova solicitação de conversa", "Ana Souza quer conversar com você"
    )


# Central: repete o push


@pytest.mark.parametrize(
    ("notification_type", "params"),
    [(CHAT_MENTION, GROUP), (CHAT_EVERYONE_MENTION, GROUP), (CHAT_REQUEST, {})],
)
def test_central_repete_o_titulo_e_o_texto_do_push(
    notification_type: str, params: dict[str, str]
) -> None:
    entry = CATALOG.get(notification_type)
    push = entry.render_push(params, SENDER)

    assert entry.render_title(params, SENDER) == push.title
    assert entry.render_summary(params, SENDER) == push.body


def test_titulo_da_central_dos_outros_tipos_continua_fixo() -> None:
    entry = CATALOG.get("files.fileReleased")
    assert entry.render_title({"fileName": "Planta"}, SENDER) == "Arquivo liberado"


# Conteudo minimo (SC-002)


@pytest.mark.parametrize("notification_type", CHAT_TYPES)
def test_nenhum_texto_alem_do_remetente_do_nome_e_da_quantidade(notification_type: str) -> None:
    entry = CATALOG.get(notification_type)
    params = {name: "VALOR" for name in entry.allowed_params}
    if "conversationType" in params:
        params["conversationType"] = "group"
    texts = [
        entry.render_push(params, SENDER),
        entry.render_push(params, None),
        _grouped(notification_type, 5, params),
        _grouped(notification_type, 5, params, None),
    ]
    for push in texts:
        assert push.title and push.body
        rest = f"{push.title} {push.body}".replace(SENDER, "").replace("VALOR", "")
        # Fora o remetente e o nome, so as palavras fixas da tabela de R5.
        assert "group" not in rest


def test_push_agrupado_nao_le_params_fora_de_push_params() -> None:
    entry = CATALOG.get(CHAT_MESSAGE)
    view = entry.push_view({**GROUP, "outro": "SEGREDO"})
    assert "outro" not in view
    assert isinstance(GroupContext(1, {}, None).params, MappingProxyType | dict)
