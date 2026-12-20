"""Regras do silêncio da conversa (SPEC-028, T004; pesquisa R1; DEC-006 q3).

O prazo é contado do momento do pedido, pelo relógio do servidor: 8 horas, 7 dias ou
sempre. O silêncio vencido deixa de valer sem rotina de limpeza.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.mute import ConversationMute, MuteDuration, mute_until

AGORA = datetime(2026, 12, 10, 13, 31, tzinfo=UTC)


def test_os_periodos_sao_os_do_contrato() -> None:
    assert {d.value for d in MuteDuration} == {"eightHours", "oneWeek", "always"}


@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        (MuteDuration.EIGHT_HOURS, AGORA + timedelta(hours=8)),
        (MuteDuration.ONE_WEEK, AGORA + timedelta(days=7)),
        (MuteDuration.ALWAYS, None),
    ],
)
def test_prazo_contado_do_pedido(duration: MuteDuration, expected: datetime | None) -> None:
    assert mute_until(duration, AGORA) == expected


def test_silencio_com_prazo_vale_ate_o_fim() -> None:
    mute = ConversationMute(MuteDuration.EIGHT_HOURS, AGORA + timedelta(hours=8))

    assert mute.is_active(AGORA)
    assert mute.is_active(AGORA + timedelta(hours=8) - timedelta(microseconds=1))
    # No fim do prazo, a conversa volta a notificar sem ação (cenário 3.5).
    assert not mute.is_active(AGORA + timedelta(hours=8))
    assert not mute.is_active(AGORA + timedelta(days=1))


def test_sempre_nao_vence() -> None:
    mute = ConversationMute(MuteDuration.ALWAYS, None)

    assert mute.is_active(AGORA + timedelta(days=3650))


def test_silencio_com_prazo_exige_o_fim_e_sempre_nao_tem() -> None:
    with pytest.raises(ValueError):
        ConversationMute(MuteDuration.ONE_WEEK, None)
    with pytest.raises(ValueError):
        ConversationMute(MuteDuration.ALWAYS, AGORA)
