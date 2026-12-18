"""Decisao dos canais automaticos a partir do estado do colaborador (T013; R3, DEC-007 q2)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.member import (
    AutomaticReason,
    InvalidMemberStateError,
    MemberState,
    MemberStatus,
    decide,
    is_older,
)

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
ACTIVE = MemberStatus.ACTIVE
INACTIVE = MemberStatus.INACTIVE


def _state(status: MemberStatus, property_id: str | None, minutes: int = 0) -> MemberState:
    return MemberState(status, property_id, T0 + timedelta(minutes=minutes))


def test_inativo_com_propriedade_e_invalido() -> None:
    with pytest.raises(InvalidMemberStateError):
        _state(INACTIVE, "p-1")


# Ordem pelo effectiveAt


def test_aviso_mais_antigo_e_ignorado() -> None:
    stored = _state(ACTIVE, "p-2", minutes=10)
    incoming = _state(ACTIVE, "p-1", minutes=5)
    assert is_older(incoming, stored)
    assert decide(incoming, stored, ("p-2",)).ignored


def test_aviso_com_o_mesmo_effective_at_e_aplicado() -> None:
    stored = _state(ACTIVE, "p-1", minutes=5)
    assert not decide(_state(ACTIVE, "p-1", minutes=5), stored, ("p-1",)).ignored


# Ativacao


def test_primeira_ativacao_com_propriedade() -> None:
    decision = decide(_state(ACTIVE, "p-1"), None)
    assert decision.join_general and decision.join_property_id == "p-1"
    assert decision.leave_property_ids == () and not decision.leave_all
    assert decision.join_reason is AutomaticReason.ACTIVATION


def test_ativo_sem_propriedade_fica_so_no_canal_geral() -> None:
    decision = decide(_state(ACTIVE, None), None)
    assert decision.join_general and decision.join_property_id is None


def test_repetir_o_mesmo_estado_nao_muda_a_participacao() -> None:
    stored = _state(ACTIVE, "p-1")
    decision = decide(_state(ACTIVE, "p-1", minutes=1), stored, ("p-1",))
    assert decision.join_property_id is None and decision.leave_property_ids == ()


def test_participacao_que_ficou_para_tras_e_corrigida() -> None:
    # Gravado como p-1, mas sem periodo vigente no canal: o aviso repetido corrige.
    decision = decide(_state(ACTIVE, "p-1", minutes=1), _state(ACTIVE, "p-1"), ())
    assert decision.join_property_id == "p-1"


# Troca de propriedade


def test_transferencia_troca_o_canal_da_propriedade() -> None:
    decision = decide(_state(ACTIVE, "p-2", minutes=1), _state(ACTIVE, "p-1"), ("p-1",))
    assert decision.join_property_id == "p-2"
    assert decision.leave_property_ids == ("p-1",)
    assert decision.join_reason is AutomaticReason.TRANSFER


def test_perder_a_lotacao_sai_do_canal_da_propriedade() -> None:
    decision = decide(_state(ACTIVE, None, minutes=1), _state(ACTIVE, "p-1"), ("p-1",))
    assert decision.join_property_id is None
    assert decision.leave_property_ids == ("p-1",)


# Inativacao e reativacao


def test_inativacao_sai_de_tudo() -> None:
    decision = decide(_state(INACTIVE, None, minutes=1), _state(ACTIVE, "p-1"), ("p-1",))
    assert decision.leave_all and not decision.join_general
    assert decision.join_property_id is None


def test_reativacao_volta_so_aos_canais_automaticos() -> None:
    decision = decide(_state(ACTIVE, "p-1", minutes=2), _state(INACTIVE, None, minutes=1))
    assert decision.join_general and decision.join_property_id == "p-1"
    assert not decision.leave_all
    assert decision.join_reason is AutomaticReason.REACTIVATION
