"""SPEC-030, historia 2 (T029): regras puras das mencoes (`validate_mentions`, pesquisa R3)."""

from __future__ import annotations

import pytest

from chat_api.domain.conversation import ConversationType
from chat_api.domain.mention import (
    MENTIONS_MAX_ITEMS,
    NO_MENTIONS,
    EveryoneNotAllowedError,
    InvalidMentionError,
    MentionInput,
    MentionNotParticipantError,
    MentionType,
    validate_mentions,
)

AUTHOR = "user-autor"
ANA = "user-ana"
BRUNO = "user-bruno"
PARTICIPANTS = (AUTHOR, ANA, BRUNO)


def _user(user_id: str, offset: int, length: int) -> MentionInput:
    return MentionInput(MentionType.USER, offset, length, user_id)


def _everyone(offset: int, length: int = 6) -> MentionInput:
    return MentionInput(MentionType.EVERYONE, offset, length)


def _check(
    body: str,
    items: list[MentionInput],
    *,
    conversation_type: ConversationType = ConversationType.GROUP,
    can_publish: bool = True,
):
    return validate_mentions(
        body,
        items,
        conversation_type=conversation_type,
        author_user_id=AUTHOR,
        participant_user_ids=PARTICIPANTS,
        author_can_publish=can_publish,
    )


def test_sem_mencao_devolve_lista_nula() -> None:
    assert _check("Bom dia", []) == NO_MENTIONS


def test_mencao_de_participante_vira_lista_na_ordem_do_texto() -> None:
    body = "@Bruno e @Ana, conferem?"
    facts = _check(body, [_user(ANA, 9, 4), _user(BRUNO, 0, 6)])

    assert facts.stored == (
        {"type": "user", "userId": BRUNO, "offset": 0, "length": 6},
        {"type": "user", "userId": ANA, "offset": 9, "length": 4},
    )
    assert facts.mentioned_user_ids == (BRUNO, ANA)
    assert facts.mentions_everyone is False


def test_offset_conta_pontos_de_codigo() -> None:
    # O emoji ocupa um ponto de codigo, como no aparelho (R3).
    body = "👍 @Ana"
    facts = _check(body, [_user(ANA, 2, 4)])

    assert facts.mentioned_user_ids == (ANA,)


def test_mesma_pessoa_duas_vezes_entra_uma_vez_no_push() -> None:
    body = "@Ana e @Ana"
    facts = _check(body, [_user(ANA, 0, 4), _user(ANA, 7, 4)])

    assert len(facts.stored or ()) == 2
    assert facts.mentioned_user_ids == (ANA,)


@pytest.mark.parametrize(
    ("offset", "length"),
    [
        (1, 4),  # o trecho nao comeca com `@`
        (0, 40),  # nao cabe no texto
        (0, 1),  # so o `@`
        (-1, 4),
    ],
)
def test_trecho_fora_da_regra_e_recusado(offset: int, length: int) -> None:
    with pytest.raises(InvalidMentionError):
        _check("@Ana chegou", [_user(ANA, offset, length)])


def test_trechos_sobrepostos_sao_recusados() -> None:
    with pytest.raises(InvalidMentionError):
        _check("@Ana Lima", [_user(ANA, 0, 9), _user(BRUNO, 0, 4)])


def test_usuario_sem_user_id_e_recusado() -> None:
    with pytest.raises(InvalidMentionError):
        _check("@Ana", [MentionInput(MentionType.USER, 0, 4)])


def test_todos_com_user_id_e_recusado() -> None:
    with pytest.raises(InvalidMentionError):
        _check("@todos", [MentionInput(MentionType.EVERYONE, 0, 6, ANA)])


def test_mais_de_50_itens_e_recusado() -> None:
    body = "@a " * (MENTIONS_MAX_ITEMS + 1)
    items = [_user(ANA, index * 3, 2) for index in range(MENTIONS_MAX_ITEMS + 1)]
    with pytest.raises(InvalidMentionError):
        _check(body, items)


def test_quem_nao_participa_e_recusado_sem_dizer_se_existe() -> None:
    # Cenario 2.5: a pessoa de fora nao vira mencao.
    with pytest.raises(MentionNotParticipantError) as caught:
        _check("@Carla", [_user("user-de-fora", 0, 6)])
    assert str(caught.value) == "mention_not_participant"


def test_o_proprio_autor_e_recusado() -> None:
    with pytest.raises(MentionNotParticipantError):
        _check("@Eu", [_user(AUTHOR, 0, 3)])


def test_todos_em_grupo_vale_para_qualquer_participante() -> None:
    # Cenario 2.3 (DEC-008 q1).
    facts = _check("@todos reuniao", [_everyone(0)], can_publish=False)

    assert facts.stored == ({"type": "everyone", "offset": 0, "length": 6},)
    assert facts.mentions_everyone is True
    assert facts.mentioned_user_ids == ()


def test_todos_em_canal_vale_para_quem_publica() -> None:
    facts = _check("@todos aviso", [_everyone(0)], conversation_type=ConversationType.CHANNEL)

    assert facts.mentions_everyone is True


def test_todos_em_canal_e_recusado_para_quem_nao_publica() -> None:
    # Cenario 2.4 e SC-003.
    with pytest.raises(EveryoneNotAllowedError) as caught:
        _check(
            "@todos aviso",
            [_everyone(0)],
            conversation_type=ConversationType.CHANNEL,
            can_publish=False,
        )
    assert str(caught.value) == "everyone_not_allowed"


def test_todos_na_conversa_1_pra_1_e_recusado() -> None:
    with pytest.raises(EveryoneNotAllowedError):
        _check("@todos oi", [_everyone(0)], conversation_type=ConversationType.DIRECT)


def test_todos_e_pessoa_juntos() -> None:
    body = "@todos e @Ana"
    facts = _check(body, [_everyone(0), _user(ANA, 9, 4)])

    assert facts.mentions_everyone is True
    assert facts.mentioned_user_ids == (ANA,)
