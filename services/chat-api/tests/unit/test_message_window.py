"""Janela de mensagens: modos, tamanhos dos lados e `hasMore*` (SPEC-026, T008; R2)."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from chat_api.domain.message_window import (
    InvalidWindowPointError,
    MessageWindow,
    MultipleWindowModesError,
    WindowMode,
    WindowQuery,
    assemble,
    window_query,
)


@dataclass(frozen=True)
class _Item:
    seq: int


def _window(visible: list[int], query: WindowQuery) -> MessageWindow[_Item]:
    """Faz o papel do repositorio sobre os `seq` visiveis, em ordem crescente."""

    split = query.split
    before = [s for s in visible if split is None or s < split]
    after = [s for s in visible if split is not None and s >= split]
    before_rows = [_Item(s) for s in reversed(before)][: query.before_limit + 1]
    after_rows = [_Item(s) for s in after][: query.after_limit + 1] if query.has_after_side else []
    return assemble(query, before_rows, after_rows)


def _seqs(window: MessageWindow[_Item]) -> list[int]:
    return [item.seq for item in window.items]


CONVERSA = list(range(1, 21))  # 20 mensagens visiveis, `seq` 1 a 20


# Sem parametro: as mais recentes.


def test_sem_parametro_devolve_as_mais_recentes_em_ordem_crescente() -> None:
    window = _window(CONVERSA, window_query(limit=5))
    assert window.mode is WindowMode.LATEST
    assert _seqs(window) == [16, 17, 18, 19, 20]
    assert window.has_more_before and not window.has_more_after and window.has_more


def test_sem_parametro_com_tudo_cabendo_nao_tem_mais() -> None:
    window = _window(CONVERSA, window_query(limit=50))
    assert _seqs(window) == CONVERSA
    assert not window.has_more_before and not window.has_more_after and not window.has_more


def test_sem_parametro_em_conversa_vazia() -> None:
    window = _window([], window_query(limit=50))
    assert window.items == () and not window.has_more_before and not window.has_more_after


# `afterSeq` (exclusivo).


def test_after_seq_devolve_as_primeiras_depois_do_ponto() -> None:
    window = _window(CONVERSA, window_query(after_seq=4, limit=3))
    assert _seqs(window) == [5, 6, 7]
    assert window.has_more_before and window.has_more_after and window.has_more


def test_after_seq_no_fim_nao_tem_mais_depois() -> None:
    window = _window(CONVERSA, window_query(after_seq=18, limit=5))
    assert _seqs(window) == [19, 20]
    assert window.has_more_before and not window.has_more_after and not window.has_more


def test_after_seq_zero_comeca_do_inicio() -> None:
    window = _window(CONVERSA, window_query(after_seq=0, limit=2))
    assert _seqs(window) == [1, 2] and not window.has_more_before


def test_after_seq_alem_do_ultimo_volta_vazio_com_mais_antes() -> None:
    window = _window(CONVERSA, window_query(after_seq=500, limit=5))
    assert window.items == ()
    assert window.has_more_before and not window.has_more_after


# `beforeSeq` (exclusivo).


def test_before_seq_devolve_as_mais_proximas_antes_do_ponto() -> None:
    window = _window(CONVERSA, window_query(before_seq=10, limit=4))
    assert _seqs(window) == [6, 7, 8, 9]
    assert window.has_more_before and window.has_more_after and window.has_more


def test_before_seq_chega_ao_inicio() -> None:
    window = _window(CONVERSA, window_query(before_seq=4, limit=10))
    assert _seqs(window) == [1, 2, 3]
    assert not window.has_more_before and window.has_more_after and not window.has_more


def test_before_seq_antes_do_primeiro_volta_vazio_com_mais_depois() -> None:
    window = _window(list(range(5, 21)), window_query(before_seq=3, limit=10))
    assert window.items == ()
    assert not window.has_more_before and window.has_more_after


def test_before_seq_alem_do_ultimo_devolve_as_mais_recentes() -> None:
    window = _window(CONVERSA, window_query(before_seq=500, limit=3))
    assert _seqs(window) == [18, 19, 20]
    assert window.has_more_before and not window.has_more_after


# `aroundSeq` (inclusivo).


def test_around_seq_com_limit_par_divide_ao_meio() -> None:
    window = _window(CONVERSA, window_query(around_seq=10, limit=6))
    assert _seqs(window) == [7, 8, 9, 10, 11, 12]
    assert window.has_more_before and window.has_more_after and window.has_more


def test_around_seq_com_limit_impar_poe_a_sobra_depois() -> None:
    query = window_query(around_seq=10, limit=5)
    assert (query.before_limit, query.after_limit) == (2, 3)
    assert _seqs(_window(CONVERSA, query)) == [8, 9, 10, 11, 12]


def test_around_seq_com_limit_1_traz_so_a_propria() -> None:
    window = _window(CONVERSA, window_query(around_seq=10, limit=1))
    assert _seqs(window) == [10]
    assert window.has_more_before and window.has_more_after


def test_around_seq_lado_curto_nao_e_completado_pelo_outro() -> None:
    window = _window(CONVERSA, window_query(around_seq=2, limit=10))
    assert _seqs(window) == [1, 2, 3, 4, 5, 6]
    assert not window.has_more_before and window.has_more_after and window.has_more

    fim = _window(CONVERSA, window_query(around_seq=19, limit=10))
    assert _seqs(fim) == [14, 15, 16, 17, 18, 19, 20]
    assert fim.has_more_before and not fim.has_more_after


def test_around_seq_invisivel_vale_como_posicao() -> None:
    visiveis = [1, 2, 3, 8, 9, 10]  # 4 a 7 fora dos periodos da pessoa
    window = _window(visiveis, window_query(around_seq=5, limit=4))
    assert _seqs(window) == [2, 3, 8, 9]
    assert 5 not in _seqs(window)
    assert window.has_more_before and window.has_more_after


def test_around_seq_alem_do_ultimo_e_antes_do_primeiro() -> None:
    alem = _window(CONVERSA, window_query(around_seq=500, limit=4))
    assert _seqs(alem) == [19, 20]
    assert alem.has_more_before and not alem.has_more_after and alem.has_more

    antes = _window(list(range(5, 21)), window_query(around_seq=1, limit=4))
    assert _seqs(antes) == [5, 6]
    assert not antes.has_more_before and antes.has_more_after


def test_around_seq_em_conversa_vazia() -> None:
    window = _window([], window_query(around_seq=1, limit=10))
    assert window.items == () and not window.has_more and not window.has_more_after


# Recusas.


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"after_seq": 1, "before_seq": 5}, "beforeSeq"),
        ({"after_seq": 1, "around_seq": 5}, "aroundSeq"),
        ({"before_seq": 1, "around_seq": 5}, "aroundSeq"),
        ({"after_seq": 1, "before_seq": 5, "around_seq": 3}, "beforeSeq"),
    ],
)
def test_mais_de_um_modo_aponta_o_segundo(params: dict[str, int], field: str) -> None:
    with pytest.raises(MultipleWindowModesError) as error:
        window_query(limit=50, **params)
    assert error.value.field == field


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"after_seq": -1}, "afterSeq"),
        ({"before_seq": 0}, "beforeSeq"),
        ({"around_seq": 0}, "aroundSeq"),
    ],
)
def test_ponto_abaixo_do_minimo_e_recusado(params: dict[str, int], field: str) -> None:
    with pytest.raises(InvalidWindowPointError) as error:
        window_query(limit=50, **params)
    assert error.value.field == field


def test_pedido_incoerente_e_recusado() -> None:
    with pytest.raises(ValueError):
        WindowQuery(WindowMode.LATEST, 3, 10)
    with pytest.raises(ValueError):
        WindowQuery(WindowMode.AROUND, None, 10)
    with pytest.raises(ValueError):
        WindowQuery(WindowMode.AFTER, 1, 0)
