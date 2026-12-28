"""Repositorio e caso de uso dos recibos de entrega e leitura (SPEC-025, T016, T011 e T012).

Idempotencia, leitura com a entrega que faltava, `delivered_seq` so para cima, nada no
canal (FR-004), nada do proprio autor nem antes da entrada (DEC-017 q3), e o aviso
`receipts` so depois do commit e so quando algum recibo mudou. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_database import requires_postgres
from chat_realtime import unit_of_work
from chat_receipts import (
    NoticeListener,
    ReceiptLogSpy,
    StatusReader,
    count_receipts,
    join,
    leave,
    marks_of,
    open_conversation,
    receipt_service,
    receipts_of,
    send,
)
from sqlalchemy import Engine

from chat_api.application.receipt_service import ImplicitDelivery
from chat_api.domain.conversation import ConversationType
from chat_api.domain.receipts import (
    DeliveryStatus,
    send_participants,
    status_from_counts,
)

pytestmark = requires_postgres

GROUP = ConversationType.GROUP
DIRECT = ConversationType.DIRECT
CHANNEL = ConversationType.CHANNEL


@pytest.fixture
def notices(clean_engine: Engine) -> Iterator[NoticeListener]:
    listener = NoticeListener()
    yield listener
    listener.close()


def _read(engine: Engine, conversation_id: str, user_id: str, up_to: int, service=None):
    """Avanca a marca de leitura e grava a leitura, como fara o `markConversationRead`."""

    service = service or receipt_service(engine)
    with unit_of_work(engine)() as repos:
        conversation = repos.conversations.get(conversation_id)
        advance = repos.messages.advance_read(conversation_id, user_id, up_to)
        return service.record_read(
            repos,
            conversation=conversation,
            recipient_user_id=user_id,
            previous_seq=advance.previous,
            current_seq=advance.current,
            correlation_id="corr-1",
        )


def _fetch(engine, conversation_id, user_id, conversation_type, up_to, service=None):
    (service or receipt_service(engine)).record_implicit_delivery(
        user_id, [ImplicitDelivery(conversation_id, conversation_type, up_to)], "corr-1"
    )


# --- confirmacao (confirmDelivery) ------------------------------------------------------


def test_confirmacao_repetida_nao_muda_delivered_at(
    clean_engine: Engine, notices: NoticeListener
) -> None:
    conversation_id = open_conversation(clean_engine, DIRECT, "u-a", "u-b")
    message = send(clean_engine, conversation_id, "u-a")
    service = receipt_service(clean_engine)

    assert service.confirm_delivery("u-b", message.id, "corr-1") is True
    first = receipts_of(clean_engine, conversation_id, "u-b")[1]
    assert service.confirm_delivery("u-b", message.id, "corr-2") is False

    assert receipts_of(clean_engine, conversation_id, "u-b")[1] == first
    assert first.read_at is None
    # Um aviso so, o da confirmacao que gravou.
    assert notices.receipts() == [
        {
            "type": "receipts",
            "conversationId": conversation_id,
            "recipientId": "u-b",
            "fromSeq": 1,
            "toSeq": 1,
            "correlationId": "corr-1",
        }
    ]


def test_confirmacao_nao_mexe_em_delivered_seq(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    send(clean_engine, conversation_id, "u-a")
    second = send(clean_engine, conversation_id, "u-a")

    receipt_service(clean_engine).confirm_delivery("u-b", second.id, None)

    assert marks_of(clean_engine, conversation_id, "u-b") == (0, 0)
    assert set(receipts_of(clean_engine, conversation_id, "u-b")) == {2}


def test_confirmacao_invalida_e_ignorada(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    message = send(clean_engine, conversation_id, "u-a")
    service = receipt_service(clean_engine)

    assert service.confirm_delivery("u-b", "nao-e-uuid", None) is False
    assert service.confirm_delivery("u-b", "00000000-0000-4000-8000-0000000000ff", None) is False
    # Quem nao participa da conversa nao ve a mensagem.
    assert service.confirm_delivery("u-fora", message.id, None) is False
    assert count_receipts(clean_engine) == 0


def test_o_proprio_autor_nao_grava(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    own = send(clean_engine, conversation_id, "u-b")
    send(clean_engine, conversation_id, "u-a")

    assert receipt_service(clean_engine).confirm_delivery("u-b", own.id, None) is False
    _fetch(clean_engine, conversation_id, "u-b", GROUP, 2)
    _read(clean_engine, conversation_id, "u-b", 2)

    assert set(receipts_of(clean_engine, conversation_id, "u-b")) == {2}


def test_mensagem_anterior_a_entrada_nao_grava(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    before = send(clean_engine, conversation_id, "u-a")
    join(clean_engine, conversation_id, "u-novo")
    after = send(clean_engine, conversation_id, "u-a")
    service = receipt_service(clean_engine)

    assert service.confirm_delivery("u-novo", before.id, None) is False
    # Mesmo pedindo o intervalo inteiro direto ao repositorio.
    with unit_of_work(clean_engine)() as repos:
        repos.receipts.record_read(conversation_id, "u-novo", 0, 2)
    assert set(receipts_of(clean_engine, conversation_id, "u-novo")) == {after.seq}


def test_quem_saiu_nao_grava(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    message = send(clean_engine, conversation_id, "u-a")
    leave(clean_engine, conversation_id, "u-b")

    assert receipt_service(clean_engine).confirm_delivery("u-b", message.id, None) is False
    assert count_receipts(clean_engine) == 0


# --- canal (FR-004) ---------------------------------------------------------------------


def test_canal_nao_grava_nada(clean_engine: Engine, notices: NoticeListener) -> None:
    conversation_id = open_conversation(clean_engine, CHANNEL, "u-a", "u-b")
    message = send(clean_engine, conversation_id, "u-a")
    service = receipt_service(clean_engine)

    assert service.confirm_delivery("u-b", message.id, None) is False
    _fetch(clean_engine, conversation_id, "u-b", CHANNEL, 1)
    assert _read(clean_engine, conversation_id, "u-b", 1) is None

    assert count_receipts(clean_engine) == 0
    assert notices.receipts() == []
    # A marca de leitura continua servindo a `hasUnread`; a de entrega nao anda.
    assert marks_of(clean_engine, conversation_id, "u-b") == (1, 0)


# --- entrega implicita (decisao D2) -----------------------------------------------------


def test_entrega_implicita_grava_ate_n_e_delivered_seq_so_avanca(
    clean_engine: Engine, notices: NoticeListener
) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    for _ in range(3):
        send(clean_engine, conversation_id, "u-a")

    _fetch(clean_engine, conversation_id, "u-b", GROUP, 2)
    assert marks_of(clean_engine, conversation_id, "u-b") == (0, 2)
    assert set(receipts_of(clean_engine, conversation_id, "u-b")) == {1, 2}

    # Pedir menos nao volta a marca; pedir alem do `last_seq` para nele.
    _fetch(clean_engine, conversation_id, "u-b", GROUP, 1)
    assert marks_of(clean_engine, conversation_id, "u-b") == (0, 2)
    _fetch(clean_engine, conversation_id, "u-b", GROUP, 99)
    assert marks_of(clean_engine, conversation_id, "u-b") == (0, 3)
    assert set(receipts_of(clean_engine, conversation_id, "u-b")) == {1, 2, 3}

    received = notices.receipts()
    assert [(n["fromSeq"], n["toSeq"]) for n in received] == [(1, 2), (3, 3)]


def test_entrega_implicita_sem_nada_novo_nao_avisa(
    clean_engine: Engine, notices: NoticeListener
) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    message = send(clean_engine, conversation_id, "u-a")
    receipt_service(clean_engine).confirm_delivery("u-b", message.id, None)
    notices.receipts()

    # A mensagem ja tinha recibo: a marca anda, mas nenhum recibo muda.
    _fetch(clean_engine, conversation_id, "u-b", GROUP, 1)

    assert marks_of(clean_engine, conversation_id, "u-b") == (0, 1)
    assert notices.receipts() == []


def test_falha_na_entrega_implicita_nao_chega_a_quem_chamou(clean_engine: Engine) -> None:
    class _Broken:
        def __call__(self):
            raise RuntimeError("banco fora")

    log = ReceiptLogSpy()
    service = receipt_service(clean_engine, log=log)
    service._unit_of_work = _Broken()

    service.record_implicit_delivery(
        "u-b", [ImplicitDelivery("00000000-0000-4000-8000-0000000000aa", GROUP, 3)], "corr-9"
    )

    assert log.failed_calls == [
        {"correlation_id": "corr-9", "origin": "fetch", "error_type": "RuntimeError"}
    ]


# --- leitura ----------------------------------------------------------------------------


def test_leitura_grava_delivered_at_quando_faltava(
    clean_engine: Engine, notices: NoticeListener
) -> None:
    conversation_id = open_conversation(clean_engine, DIRECT, "u-a", "u-b")
    first = send(clean_engine, conversation_id, "u-a")
    send(clean_engine, conversation_id, "u-a")
    receipt_service(clean_engine).confirm_delivery("u-b", first.id, None)
    confirmed = receipts_of(clean_engine, conversation_id, "u-b")[1]
    notices.receipts()

    change = _read(clean_engine, conversation_id, "u-b", 2)

    rows = receipts_of(clean_engine, conversation_id, "u-b")
    assert change is not None and (change.from_seq, change.to_seq, change.messages) == (1, 2, 2)
    # A entrega ja gravada nao muda; a que faltava recebe a hora da leitura.
    assert rows[1].delivered_at == confirmed.delivered_at
    assert rows[1].read_at >= rows[1].delivered_at
    assert rows[2].delivered_at == rows[2].read_at
    assert marks_of(clean_engine, conversation_id, "u-b") == (2, 2)
    assert [(n["fromSeq"], n["toSeq"]) for n in notices.receipts()] == [(1, 2)]


def test_leitura_repetida_nao_muda_read_at(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    send(clean_engine, conversation_id, "u-a")
    _read(clean_engine, conversation_id, "u-b", 1)
    first = receipts_of(clean_engine, conversation_id, "u-b")[1]

    # A marca nao avanca: nada a gravar. E mesmo pedido direto, `read_at` nao muda.
    assert _read(clean_engine, conversation_id, "u-b", 1) is None
    with unit_of_work(clean_engine)() as repos:
        assert repos.receipts.record_read(conversation_id, "u-b", 0, 1) is None

    assert receipts_of(clean_engine, conversation_id, "u-b")[1] == first


def test_leitura_em_solicitacoes_grava_so_a_entrega(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, DIRECT, "u-a", "u-b")
    send(clean_engine, conversation_id, "u-a")
    reader = StatusReader()
    reader.statuses[(conversation_id, "u-b")] = "pending"

    change = _read(
        clean_engine, conversation_id, "u-b", 1, service=receipt_service(clean_engine, reader)
    )

    assert change is not None
    row = receipts_of(clean_engine, conversation_id, "u-b")[1]
    assert row.read_at is None and row.delivered_at is not None
    assert marks_of(clean_engine, conversation_id, "u-b") == (1, 1)

    # Leitura no aceite (decisao D4): `read_at` nas mensagens ate o `last_read_seq`.
    with unit_of_work(clean_engine)() as repos:
        accepted = repos.receipts.record_read_on_accept(conversation_id, "u-b")
    assert accepted is not None and accepted.messages == 1
    assert receipts_of(clean_engine, conversation_id, "u-b")[1].read_at is not None


# --- aviso so depois do commit ----------------------------------------------------------


def test_aviso_so_sai_depois_do_commit(clean_engine: Engine, notices: NoticeListener) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    send(clean_engine, conversation_id, "u-a")
    service = receipt_service(clean_engine)

    class _Rollback(Exception):
        pass

    with pytest.raises(_Rollback), unit_of_work(clean_engine)() as repos:
        conversation = repos.conversations.get(conversation_id)
        advance = repos.messages.advance_read(conversation_id, "u-b", 1)
        assert service.record_read(
            repos,
            conversation=conversation,
            recipient_user_id="u-b",
            previous_seq=advance.previous,
            current_seq=advance.current,
            correlation_id=None,
        )
        raise _Rollback

    assert notices.receipts() == []
    assert count_receipts(clean_engine) == 0
    assert marks_of(clean_engine, conversation_id, "u-b") == (0, 0)

    _read(clean_engine, conversation_id, "u-b", 1)
    assert len(notices.receipts()) == 1


# --- T011 e T012: marcas da participacao ------------------------------------------------


def test_advance_read_devolve_a_marca_anterior_e_a_nova(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    for _ in range(3):
        send(clean_engine, conversation_id, "u-a")

    with unit_of_work(clean_engine)() as repos:
        first = repos.messages.advance_read(conversation_id, "u-b", 2)
        lower = repos.messages.advance_read(conversation_id, "u-b", 1)
        beyond = repos.messages.advance_read(conversation_id, "u-b", 50)
        outside = repos.messages.advance_read(conversation_id, "u-fora", 1)

    assert (first.previous, first.current, first.advanced) == (0, 2, True)
    assert (lower.previous, lower.current, lower.advanced) == (2, 2, False)
    assert (beyond.previous, beyond.current) == (2, 3)
    assert outside is None


def test_entrada_comeca_delivered_seq_no_last_seq(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b")
    send(clean_engine, conversation_id, "u-a")
    send(clean_engine, conversation_id, "u-a")

    join(clean_engine, conversation_id, "u-novo")

    assert marks_of(clean_engine, conversation_id, "u-novo") == (2, 2)


# --- consultas do resumo ----------------------------------------------------------------


def test_contagens_e_recibos_de_uma_mensagem(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, GROUP, "u-a", "u-b", "u-c", "u-d")
    message = send(clean_engine, conversation_id, "u-a")
    other = send(clean_engine, conversation_id, "u-b")
    join(clean_engine, conversation_id, "u-depois")
    _read(clean_engine, conversation_id, "u-b", 1)
    receipt_service(clean_engine).confirm_delivery("u-c", message.id, None)
    leave(clean_engine, conversation_id, "u-d")

    with unit_of_work(clean_engine)() as repos:
        counts = repos.receipts.counts_for_messages(conversation_id, [message.id, other.id])
        info = repos.receipts.message_receipts(conversation_id, message.id)

    # u-d saiu e deixa de contar; u-depois entrou depois do envio.
    assert counts[message.id].counting == 2
    assert (counts[message.id].delivered, counts[message.id].read) == (2, 1)
    assert status_from_counts(
        counting=counts[message.id].counting,
        delivered=counts[message.id].delivered,
        read=counts[message.id].read,
    ) is DeliveryStatus.DELIVERED
    # A mensagem de u-b conta u-a, u-c (u-d saiu).
    assert counts[other.id].counting == 2

    participants = send_participants(
        author_user_id="u-a",
        created_at=message.created_at,
        periods=info.periods,
        receipts=info.receipts,
    )
    by_user = {p.user_id: p for p in participants}
    assert set(by_user) == {"u-b", "u-c", "u-d"}
    assert by_user["u-d"].left_at is not None and not by_user["u-d"].counts
    assert by_user["u-b"].receipt.read_at is not None
    assert by_user["u-c"].receipt.read_at is None
