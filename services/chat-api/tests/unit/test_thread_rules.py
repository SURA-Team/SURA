"""SPEC-030, historia 3 (T043): plateia da thread (cenario 3.5, N7) e regras de thread e
citacao (pesquisa R4 e R5: um nivel; citar e responder em thread sao excludentes)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from chat_api.domain.message import DeletionReason, Message
from chat_api.domain.participation import SeqRange
from chat_api.domain.reply import (
    ReplyAndThreadTogetherError,
    ReplyTargetNotFoundError,
    check_reply_target,
    thread_audience,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
ALL = (SeqRange(after_seq=0),)

ROOT = Message(
    id="m-raiz",
    conversation_id="c-1",
    seq=3,
    author_user_id="u-ana",
    client_message_id="cm-1",
    body="Quem cobre o turno?",
    created_at=NOW,
)


# --- Plateia -----------------------------------------------------------------------


def test_plateia_tem_autor_da_raiz_quem_respondeu_e_mencionados() -> None:
    audience = thread_audience(
        root_author_user_id="u-ana",
        previous_reply_author_ids=["u-bruno"],
        mentioned_user_ids=["u-carla"],
        current_participant_ids=["u-ana", "u-bruno", "u-carla", "u-dani", "u-eu"],
        replier_user_id="u-eu",
    )

    assert audience == ("u-ana", "u-bruno", "u-carla")


def test_plateia_nao_tem_quem_responde_nem_repete() -> None:
    audience = thread_audience(
        root_author_user_id="u-ana",
        previous_reply_author_ids=["u-ana", "u-bruno"],
        mentioned_user_ids=["u-bruno", "u-ana"],
        current_participant_ids=["u-ana", "u-bruno"],
        replier_user_id="u-ana",
    )

    assert audience == ("u-bruno",)


def test_plateia_so_tem_participantes_vigentes() -> None:
    # `u-bruno` respondeu e depois saiu do grupo.
    audience = thread_audience(
        root_author_user_id="u-ana",
        previous_reply_author_ids=["u-bruno"],
        mentioned_user_ids=[],
        current_participant_ids=["u-ana", "u-eu"],
        replier_user_id="u-eu",
    )

    assert audience == ("u-ana",)


# --- Regras do envio ----------------------------------------------------------------


def _check(
    *,
    reply_to: str | None = None,
    thread_root: str | None = None,
    target: Message | None = ROOT,
    ranges: tuple[SeqRange, ...] = ALL,
) -> None:
    check_reply_target(
        reply_to_message_id=reply_to,
        thread_root_id=thread_root,
        conversation_id="c-1",
        target=target,
        author_ranges=ranges,
    )


def test_sem_citacao_nem_thread_nada_a_conferir() -> None:
    _check(target=None)


def test_citacao_e_thread_juntas_sao_recusadas() -> None:
    with pytest.raises(ReplyAndThreadTogetherError):
        _check(reply_to="m-raiz", thread_root="m-raiz")


@pytest.mark.parametrize("field", ["reply_to", "thread_root"])
def test_alvo_valido_e_aceito(field: str) -> None:
    _check(**{field: "m-raiz"})


@pytest.mark.parametrize(
    "target",
    [
        None,
        replace(ROOT, conversation_id="c-outra"),
        replace(
            ROOT,
            deleted_at=NOW,
            deleted_by_user_id="u-ana",
            deletion_reason=DeletionReason.AUTHOR,
        ),
    ],
    ids=["inexistente", "outra-conversa", "excluida"],
)
@pytest.mark.parametrize("field", ["reply_to", "thread_root"])
def test_alvo_invalido_e_nao_encontrado(field: str, target: Message | None) -> None:
    with pytest.raises(ReplyTargetNotFoundError):
        _check(**{field: "m-raiz"}, target=target)


@pytest.mark.parametrize("field", ["reply_to", "thread_root"])
def test_alvo_de_antes_da_entrada_do_autor_e_nao_encontrado(field: str) -> None:
    with pytest.raises(ReplyTargetNotFoundError):
        _check(**{field: "m-raiz"}, ranges=(SeqRange(after_seq=10),))


def test_thread_tem_um_nivel_so() -> None:
    reply_in_thread = replace(ROOT, id="m-resp", seq=4, thread_root_id="m-raiz")

    with pytest.raises(ReplyTargetNotFoundError):
        _check(thread_root="m-resp", target=reply_in_thread)


def test_resposta_em_thread_pode_ser_citada() -> None:
    reply_in_thread = replace(ROOT, id="m-resp", seq=4, thread_root_id="m-raiz")

    _check(reply_to="m-resp", target=reply_in_thread)
