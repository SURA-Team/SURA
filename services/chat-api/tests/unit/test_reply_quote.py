"""SPEC-030, historia 3 (T042): montagem de `replyTo` (pesquisa R4; DEC-017 q3) e o
excerto de 120 caracteres sem marcacao (`MessageReplyTo` do contrato)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from chat_api.domain.message import DeletionReason, Message, MessageKind
from chat_api.domain.participation import SeqRange
from chat_api.domain.reply import (
    EXCERPT_MAX_LENGTH,
    ReplyQuote,
    excerpt_of,
    quote_for_viewer,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
ALL = (SeqRange(after_seq=0),)

ORIGINAL = Message(
    id="m-1",
    conversation_id="c-1",
    seq=5,
    author_user_id="u-ana",
    client_message_id="cm-1",
    body="**Confere** o quarto 304?",
    created_at=NOW,
)


def test_citada_visivel_leva_autor_tipo_e_excerto_sem_marcacao() -> None:
    quote = quote_for_viewer("m-1", ORIGINAL, ALL)

    assert quote == ReplyQuote(
        message_id="m-1",
        seq=5,
        author_user_id="u-ana",
        kind=MessageKind.TEXT,
        excerpt="Confere o quarto 304?",
    )


def test_citada_editada_aparece_como_ficou() -> None:
    edited = replace(ORIGINAL, body="Confere o 305?", edited_at=NOW)

    assert quote_for_viewer("m-1", edited, ALL).excerpt == "Confere o 305?"


def test_citada_excluida_leva_so_o_aviso() -> None:
    deleted = replace(
        ORIGINAL,
        deleted_at=NOW,
        deleted_by_user_id="u-ana",
        deletion_reason=DeletionReason.AUTHOR,
    )

    quote = quote_for_viewer("m-1", deleted, ALL)

    assert quote.deleted is deleted
    assert quote.seq == 5
    assert quote.author_user_id is None
    assert quote.excerpt is None
    assert quote.unavailable is False


def test_citada_de_antes_da_entrada_de_quem_le_e_indisponivel() -> None:
    # Quem le entrou no `seq` 10: a citada (seq 5) fica fora do periodo dele.
    quote = quote_for_viewer("m-1", ORIGINAL, (SeqRange(after_seq=10),))

    assert quote == ReplyQuote(message_id="m-1", unavailable=True)


def test_citada_expurgada_e_indisponivel() -> None:
    assert quote_for_viewer("m-1", None, ALL) == ReplyQuote(
        message_id="m-1", unavailable=True
    )


def test_figurinha_citada_nao_tem_excerto() -> None:
    sticker = replace(ORIGINAL, kind=MessageKind.STICKER, body=None, sticker_id="s-1")

    quote = quote_for_viewer("m-1", sticker, ALL)

    assert quote.kind is MessageKind.STICKER
    assert quote.excerpt is None


def test_excerto_corta_em_120_caracteres() -> None:
    body = "a" * 200

    assert excerpt_of(body) == "a" * EXCERPT_MAX_LENGTH


def test_excerto_junta_quebras_e_espacos() -> None:
    assert excerpt_of("linha 1\n\n- item\n  fim") == "linha 1 item fim"


def test_excerto_de_link_fica_com_o_texto() -> None:
    assert excerpt_of("veja [o manual](https://exemplo.com.br)") == "veja o manual"
