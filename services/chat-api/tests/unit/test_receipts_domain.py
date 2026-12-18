"""Dominio dos recibos de entrega e leitura (SPEC-025, T008).

Cenarios 2.4 e 2.5, FR-008, DEC-053 q1 e decisao D7 do plano.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.conversation import ConversationType
from chat_api.domain.receipts import (
    DeliveryStatus,
    ParticipationPeriod,
    Receipt,
    may_record,
    send_participants,
    status_from_counts,
    summarize,
)

T0 = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
SENT_AT = T0 + timedelta(hours=1)
AUTHOR = "u-autor"


def _at(minutes: int) -> datetime:
    return SENT_AT + timedelta(minutes=minutes)


def _participants(periods, receipts=None):
    return send_participants(
        author_user_id=AUTHOR,
        created_at=SENT_AT,
        periods=periods,
        receipts=receipts or {},
    )


def test_cenario_2_5_quem_entrou_depois_do_envio_nao_aparece() -> None:
    periods = [
        ParticipationPeriod(AUTHOR, T0),
        ParticipationPeriod("u-1", T0),
        ParticipationPeriod("u-depois", _at(5)),
    ]

    assert [p.user_id for p in _participants(periods)] == ["u-1"]


def test_o_autor_nunca_e_participante_do_envio() -> None:
    assert _participants([ParticipationPeriod(AUTHOR, T0)]) == []


def test_quem_entrou_no_instante_do_envio_aparece() -> None:
    periods = [ParticipationPeriod("u-1", SENT_AT)]

    assert [p.user_id for p in _participants(periods)] == ["u-1"]


def test_quem_saiu_antes_do_envio_nao_aparece() -> None:
    periods = [ParticipationPeriod("u-1", T0, left_at=SENT_AT - timedelta(seconds=1))]

    assert _participants(periods) == []


def test_dec_053_q1_quem_saiu_depois_do_envio_aparece_com_a_saida_e_deixa_de_contar() -> None:
    periods = [
        ParticipationPeriod("u-1", T0),
        ParticipationPeriod("u-saiu", T0, left_at=_at(10)),
    ]
    receipts = {"u-1": Receipt(delivered_at=_at(1), read_at=_at(2))}

    participants = {p.user_id: p for p in _participants(periods, receipts)}

    assert participants["u-saiu"].left_at == _at(10)
    assert not participants["u-saiu"].counts
    assert participants["u-1"].counts
    # Quem saiu sem ler nao segura o "lida" (FR-008, DEC-053 q1).
    assert summarize(list(participants.values())) is DeliveryStatus.READ


def test_d7_quem_saiu_e_voltou_conta_como_quem_saiu() -> None:
    periods = [
        ParticipationPeriod("u-1", T0),
        ParticipationPeriod("u-volta", T0, left_at=_at(10)),
        ParticipationPeriod("u-volta", _at(20)),
    ]
    receipts = {"u-1": Receipt(delivered_at=_at(1))}

    participants = _participants(periods, receipts)

    volta = [p for p in participants if p.user_id == "u-volta"]
    assert len(volta) == 1
    assert volta[0].left_at == _at(10)
    assert not volta[0].counts
    assert summarize(participants) is DeliveryStatus.DELIVERED


def test_o_recibo_de_cada_participante_vem_pelo_usuario() -> None:
    periods = [ParticipationPeriod("u-1", T0), ParticipationPeriod("u-2", T0)]
    receipts = {"u-2": Receipt(delivered_at=_at(1))}

    participants = {p.user_id: p for p in _participants(periods, receipts)}

    assert participants["u-1"].receipt == Receipt()
    assert participants["u-2"].receipt.delivered_at == _at(1)


def test_cenario_2_4_lida_so_quando_todos_que_contam_leram() -> None:
    periods = [ParticipationPeriod(f"u-{i}", T0) for i in range(3)]
    receipts = {
        "u-0": Receipt(_at(1), _at(2)),
        "u-1": Receipt(_at(1), _at(3)),
        "u-2": Receipt(_at(1)),
    }

    assert summarize(_participants(periods, receipts)) is DeliveryStatus.DELIVERED

    receipts["u-2"] = Receipt(_at(1), _at(4))
    assert summarize(_participants(periods, receipts)) is DeliveryStatus.READ


def test_cenario_2_4_entregue_so_quando_chegou_a_todos() -> None:
    periods = [ParticipationPeriod(f"u-{i}", T0) for i in range(3)]
    receipts = {"u-0": Receipt(_at(1), _at(2)), "u-1": Receipt(_at(1))}

    assert summarize(_participants(periods, receipts)) is DeliveryStatus.SENT


def test_lista_vazia_da_enviada() -> None:
    assert summarize([]) is DeliveryStatus.SENT


def test_todos_sairam_da_enviada() -> None:
    periods = [ParticipationPeriod("u-1", T0, left_at=_at(1))]
    receipts = {"u-1": Receipt(_at(0), _at(0))}

    assert summarize(_participants(periods, receipts)) is DeliveryStatus.SENT


@pytest.mark.parametrize(
    ("counting", "delivered", "read", "expected"),
    [
        (0, 0, 0, DeliveryStatus.SENT),
        (2, 1, 0, DeliveryStatus.SENT),
        (2, 2, 1, DeliveryStatus.DELIVERED),
        (2, 2, 2, DeliveryStatus.READ),
        (1, 1, 1, DeliveryStatus.READ),
    ],
)
def test_status_pelas_contagens(counting, delivered, read, expected) -> None:
    assert status_from_counts(counting=counting, delivered=delivered, read=read) is expected


@pytest.mark.parametrize(
    ("conversation_type", "recipient", "created_at", "expected"),
    [
        (ConversationType.DIRECT, "u-1", SENT_AT, True),
        (ConversationType.GROUP, "u-1", SENT_AT, True),
        # FR-004: canal nunca grava.
        (ConversationType.CHANNEL, "u-1", SENT_AT, False),
        # O proprio autor nunca grava.
        (ConversationType.GROUP, AUTHOR, SENT_AT, False),
        # Mensagem anterior a entrada de quem recebe (DEC-017 q3).
        (ConversationType.GROUP, "u-1", T0 - timedelta(seconds=1), False),
        (ConversationType.GROUP, "u-1", T0, True),
    ],
)
def test_quem_grava(conversation_type, recipient, created_at, expected) -> None:
    assert (
        may_record(
            conversation_type=conversation_type,
            recipient_user_id=recipient,
            author_user_id=AUTHOR,
            message_created_at=created_at,
            recipient_joined_at=T0,
        )
        is expected
    )
