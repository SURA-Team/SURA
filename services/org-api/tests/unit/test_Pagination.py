"""Testes da paginacao das listagens (TASK-ORG-011)."""

from __future__ import annotations

from org_api.application.pagination import Slice, paginate

ITEMS = tuple(range(1, 8))  # 7 itens


def _fetch(offset: int, limit: int) -> Slice[int]:
    return Slice(items=ITEMS[offset : offset + limit], total_items=len(ITEMS))


def test_PrimeiraPaginaDevolveATotalizacao() -> None:
    result = paginate(_fetch, page=1, page_size=3)

    assert result.items == (1, 2, 3)
    assert (result.page, result.page_size, result.total_items, result.total_pages) == (1, 3, 7, 3)


def test_PaginaAlemDaUltimaDevolveAUltimaComOSeuNumero() -> None:
    result = paginate(_fetch, page=9, page_size=3)

    assert result.items == (7,)
    assert result.page == 3
    assert result.total_pages == 3


def test_SemResultadosManteveAPaginaPedidaETotalZero() -> None:
    result = paginate(lambda offset, limit: Slice(items=(), total_items=0), page=4, page_size=3)

    assert result.items == ()
    assert (result.page, result.total_items, result.total_pages) == (4, 0, 0)
