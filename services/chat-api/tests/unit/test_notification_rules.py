"""Quem recebe o aviso e com que tipo (SPEC-028, T033; pesquisa R4 e R5; D5 a D8).

Cada linha da tabela de R5, com mencao, @todos e solicitacao por dados de teste (a
mencao real e da SPEC-030), o nome da conversa de cada forma, a divisao em partes de 500
e o conteudo do evento: so identificadores, o tipo e o nome da conversa (cenarios 2.1,
2.2, 3.2 a 3.4, 4.1 e 4.2).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
)
from chat_api.domain.conversation_request import RequestEffect
from chat_api.domain.notification_rules import (
    GENERAL_CHANNEL_NAME,
    MAX_RECIPIENTS_PER_EVENT,
    ChatNotificationType,
    MessageFacts,
    RecipientFacts,
    conversation_name,
    notification_type_for,
    plan_notifications,
)

AT = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
T = ChatNotificationType


def _type(
    *,
    muted: bool = False,
    effect: RequestEffect = RequestEffect.NONE,
    mentioned: bool = False,
    everyone: bool = False,
) -> ChatNotificationType | None:
    return notification_type_for(
        RecipientFacts("u-2", unread_count=1, muted=muted),
        request_effect=effect,
        mentioned=mentioned,
        mentions_everyone=everyone,
    )


# Tabela de R5


def test_conversa_comum_publica_mensagem() -> None:
    assert _type() is T.MESSAGE


def test_silenciada_sem_mencao_nao_publica() -> None:
    # Cenario 3.2: silenciada, nada de push.
    assert _type(muted=True) is None


@pytest.mark.parametrize("muted", [False, True])
def test_mencao_fura_o_silencio(muted: bool) -> None:
    # Cenario 3.3.
    assert _type(muted=muted, mentioned=True) is T.MENTION


@pytest.mark.parametrize("muted", [False, True])
def test_todos_fura_o_silencio(muted: bool) -> None:
    # Cenario 3.4.
    assert _type(muted=muted, everyone=True) is T.EVERYONE_MENTION


def test_mencao_vale_mais_que_todos() -> None:
    assert _type(mentioned=True, everyone=True) is T.MENTION


@pytest.mark.parametrize("muted", [False, True])
def test_solicitacao_nova_publica_solicitacao(muted: bool) -> None:
    # Cenario 4.1.
    assert _type(muted=muted, effect=RequestEffect.REQUEST_OPENED) is T.REQUEST


@pytest.mark.parametrize("mentioned", [False, True])
def test_solicitacao_ja_aberta_ou_arquivada_nao_publica(mentioned: bool) -> None:
    # Cenario 4.2 e as mensagens seguintes da solicitacao (4.1).
    assert _type(effect=RequestEffect.REQUEST_QUIET, mentioned=mentioned) is None


# Nome da conversa


def test_nome_da_conversa_de_cada_forma() -> None:
    group = ConversationShape(ConversationType.GROUP, name="Recepção")
    manual = ConversationShape(
        ConversationType.CHANNEL, channel_kind=ChannelKind.MANUAL, name="Avisos"
    )
    general = ConversationShape(ConversationType.CHANNEL, channel_kind=ChannelKind.GENERAL)
    prop = ConversationShape(
        ConversationType.CHANNEL, channel_kind=ChannelKind.PROPERTY, property_id="p-1"
    )
    direct = ConversationShape(ConversationType.DIRECT, direct_key="u-1:u-2")

    assert conversation_name(group, None) == "Recepção"
    assert conversation_name(manual, None) == "Avisos"
    assert conversation_name(general, None) == GENERAL_CHANNEL_NAME == "Rede Andrade — Geral"
    assert conversation_name(prop, "Hotel Batel") == "Hotel Batel"
    # Sem resposta de Estrutura Organizacional, o parametro nao vai.
    assert conversation_name(prop, None) is None
    assert conversation_name(direct, "x") is None


# Eventos


def _facts(**overrides: object) -> MessageFacts:
    values: dict[str, object] = {
        "message_id": "m-1",
        "conversation_id": "c-1",
        "conversation_type": ConversationType.GROUP,
        "conversation_name": "Recepção",
        "author_id": "u-1",
        "occurred_at": AT,
        "request_effect": RequestEffect.NONE,
    }
    values.update(overrides)
    return MessageFacts(**values)  # type: ignore[arg-type]


def test_mensagem_comum_agrupa_por_conversa_com_as_nao_lidas() -> None:
    [event] = plan_notifications(
        _facts(),
        [RecipientFacts("u-2", unread_count=3, muted=False), RecipientFacts("u-3", 1, False)],
    )

    assert event.type is T.MESSAGE
    assert event.event_key == "m-1:chat.message:1"
    assert event.item_id == "c-1"
    assert event.actor_id == "u-1"
    assert event.group_key is None
    assert event.occurred_at == AT
    assert event.recipients == (("u-2", 3), ("u-3", 1))
    assert dict(event.params) == {"conversationType": "group", "conversationName": "Recepção"}


def test_autor_nao_recebe() -> None:
    assert plan_notifications(_facts(), [RecipientFacts("u-1", 1, False)]) == []


def test_silenciado_fica_fora_e_mencionado_vai_por_mensagem() -> None:
    events = plan_notifications(
        _facts(mentioned_user_ids=frozenset({"u-3"})),
        [RecipientFacts("u-2", 1, True), RecipientFacts("u-3", 1, True), RecipientFacts("u-4", 2, False)],
    )

    by_type = {event.type: event for event in events}
    assert set(by_type) == {T.MESSAGE, T.MENTION}
    assert by_type[T.MESSAGE].recipients == (("u-4", 2),)
    mention = by_type[T.MENTION]
    assert mention.recipients == (("u-3", None),)
    assert mention.group_key == "m-1"
    assert mention.event_key == "m-1:chat.mention:1"


def test_todos_vai_a_todos_menos_o_autor() -> None:
    [event] = plan_notifications(
        _facts(mentions_everyone=True),
        [RecipientFacts("u-1", 0, False), RecipientFacts("u-2", 1, True), RecipientFacts("u-3", 1, False)],
    )

    assert event.type is T.EVERYONE_MENTION
    assert [r[0] for r in event.recipients] == ["u-2", "u-3"]
    assert all(pending is None for _, pending in event.recipients)


def test_solicitacao_nao_leva_params() -> None:
    [event] = plan_notifications(
        _facts(
            conversation_type=ConversationType.DIRECT,
            conversation_name=None,
            request_effect=RequestEffect.REQUEST_OPENED,
        ),
        [RecipientFacts("u-2", 1, False)],
    )

    assert event.type is T.REQUEST
    assert dict(event.params) == {}
    assert event.group_key == "m-1"


def test_conversa_1_pra_1_sem_nome() -> None:
    [event] = plan_notifications(
        _facts(conversation_type=ConversationType.DIRECT, conversation_name=None),
        [RecipientFacts("u-2", 2, False)],
    )

    assert dict(event.params) == {"conversationType": "direct"}


def test_mais_de_500_destinatarios_dividem_o_evento() -> None:
    recipients = [RecipientFacts(f"u-{n}", 1, False) for n in range(2, 2 + 1201)]

    events = plan_notifications(_facts(), recipients)

    assert [len(event.recipients) for event in events] == [500, 500, 201]
    assert MAX_RECIPIENTS_PER_EVENT == 500
    assert [event.event_key for event in events] == [
        "m-1:chat.message:1",
        "m-1:chat.message:2",
        "m-1:chat.message:3",
    ]


def test_nao_lidas_nunca_abaixo_de_um() -> None:
    [event] = plan_notifications(_facts(), [RecipientFacts("u-2", 0, False)])
    assert event.recipients == (("u-2", 1),)


# Resposta em thread (SPEC-030, N7)


def _all() -> list[RecipientFacts]:
    return [RecipientFacts(uid, 1, muted) for uid, muted in (("u-2", False), ("u-3", True), ("u-4", False))]


def test_thread_avisa_so_a_plateia() -> None:
    [event] = plan_notifications(_facts(thread_audience_user_ids=frozenset({"u-2"})), _all())

    assert event.type is T.MESSAGE
    assert event.recipients == (("u-2", 1),)


def test_thread_sem_plateia_nao_avisa() -> None:
    assert plan_notifications(_facts(thread_audience_user_ids=frozenset()), _all()) == []


def test_thread_silenciado_na_plateia_so_recebe_se_mencionado() -> None:
    facts = _facts(
        thread_audience_user_ids=frozenset({"u-2", "u-3"}), mentioned_user_ids=frozenset({"u-3"})
    )

    by_type = {event.type: event for event in plan_notifications(facts, _all())}
    assert by_type[T.MESSAGE].recipients == (("u-2", 1),)
    assert by_type[T.MENTION].recipients == (("u-3", None),)


def test_thread_com_todos_chama_todos() -> None:
    # Decisão da Bianca (2026-12-19): o @todos na thread vale como fora dela.
    facts = _facts(thread_audience_user_ids=frozenset({"u-2"}), mentions_everyone=True)

    [event] = plan_notifications(facts, _all())
    assert event.type is T.EVERYONE_MENTION
    assert [r[0] for r in event.recipients] == ["u-2", "u-3", "u-4"]
