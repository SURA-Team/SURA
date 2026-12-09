"""Periodos de participacao e sucessao do dono (T012; FR-010b, pesquisa R7)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.conversation import ParticipantRole
from chat_api.domain.participation import (
    InvalidSuccessorError,
    LeftReason,
    ParticipationClosedError,
    SuccessorRequiredError,
    open_period,
    successor_on_inactivation,
    successor_on_leave,
)

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def test_abrir_periodo_comeca_vigente() -> None:
    period = open_period("u-1", T0)
    assert period.is_current and period.role is ParticipantRole.MEMBER
    assert period.can_publish is False


def test_encerrar_periodo_guarda_data_e_motivo() -> None:
    closed = open_period("u-1", T0).close(T0 + timedelta(hours=1), LeftReason.TRANSFERRED)
    assert not closed.is_current
    assert closed.left_at == T0 + timedelta(hours=1)
    assert closed.left_reason is LeftReason.TRANSFERRED
    assert closed.removed_by is None


def test_remocao_guarda_quem_removeu() -> None:
    closed = open_period("u-1", T0).close(T0, LeftReason.REMOVED, removed_by="u-9")
    assert closed.removed_by == "u-9"


def test_quem_removeu_so_vale_na_remocao() -> None:
    with pytest.raises(ValueError):
        open_period("u-1", T0).close(T0, LeftReason.LEFT, removed_by="u-9")


def test_periodo_encerrado_nao_fecha_de_novo() -> None:
    closed = open_period("u-1", T0).close(T0, LeftReason.LEFT)
    with pytest.raises(ParticipationClosedError):
        closed.close(T0, LeftReason.LEFT)


def test_saida_nunca_antes_da_entrada() -> None:
    closed = open_period("u-1", T0).close(T0 - timedelta(minutes=5), LeftReason.LEFT)
    assert closed.left_at == T0


def test_promover_a_dono_no_canal_manual_passa_a_publicar() -> None:
    promoted = open_period("u-2", T0).promote_to_owner(publishes=True)
    assert promoted.role is ParticipantRole.OWNER and promoted.can_publish is True


def test_promover_a_dono_no_grupo_nao_mexe_em_quem_publica() -> None:
    promoted = open_period("u-2", T0).promote_to_owner(publishes=False)
    assert promoted.role is ParticipantRole.OWNER and promoted.can_publish is False


# Saida do dono


def _group() -> list:
    return [
        open_period("dono", T0, role=ParticipantRole.OWNER),
        open_period("u-2", T0 + timedelta(minutes=1)),
        open_period("u-3", T0 + timedelta(minutes=2)),
        open_period("u-4", T0).close(T0 + timedelta(minutes=3), LeftReason.LEFT),
    ]


def test_dono_que_sai_sem_sucessor_com_outros_participantes_e_recusado() -> None:
    # Cenario 3.6.
    with pytest.raises(SuccessorRequiredError):
        successor_on_leave("dono", _group(), None)


def test_sucessor_precisa_ser_participante_vigente() -> None:
    with pytest.raises(InvalidSuccessorError):
        successor_on_leave("dono", _group(), "u-4")
    with pytest.raises(InvalidSuccessorError):
        successor_on_leave("dono", _group(), "estranho")
    with pytest.raises(InvalidSuccessorError):
        successor_on_leave("dono", _group(), "dono")


def test_sucessor_valido_e_aceito() -> None:
    assert successor_on_leave("dono", _group(), "u-3") == "u-3"


def test_ultimo_participante_sai_sem_sucessor() -> None:
    alone = [open_period("dono", T0, role=ParticipantRole.OWNER)]
    assert successor_on_leave("dono", alone, None) is None


# Inativacao do dono


def test_inativacao_do_dono_passa_a_quem_entrou_primeiro() -> None:
    # Cenario 3.7: o periodo encerrado de u-4, mais antigo, nao conta.
    assert successor_on_inactivation("dono", _group()) == "u-2"


def test_empate_na_entrada_desempata_pelo_identificador() -> None:
    tied = [
        open_period("dono", T0, role=ParticipantRole.OWNER),
        open_period("u-b", T0),
        open_period("u-a", T0),
    ]
    assert successor_on_inactivation("dono", tied) == "u-a"


def test_inativacao_do_dono_sozinho_nao_tem_sucessor() -> None:
    assert successor_on_inactivation("dono", [open_period("dono", T0)]) is None
