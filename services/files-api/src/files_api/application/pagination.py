"""Paginacao das listagens, com a regra da ultima pagina do contrato.

O parametro `page` do contrato de Arquivos diz que, quando a pagina pedida passa da
ultima e ha resultados, o servidor devolve o conteudo e o numero da ultima pagina.
Mesma regra das listagens de Estrutura Organizacional.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Slice[T]:
    """Fatia de uma listagem e o total de itens que atendem aos filtros."""

    items: tuple[T, ...]
    total_items: int


@dataclass(frozen=True, slots=True)
class PagedResult[T]:
    """Pagina devolvida: a efetiva (que pode ser a ultima) e os totais."""

    items: tuple[T, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


def paginate[T](
    fetch: Callable[[int, int], Slice[T]],
    page: int,
    page_size: int,
) -> PagedResult[T]:
    """Busca a pagina pedida e, se ela passar da ultima, busca a ultima.

    `fetch(offset, limit)` devolve a fatia pedida e o total de itens. Sem resultados,
    `total_pages` e 0 e a pagina pedida e mantida.
    """

    result = fetch((page - 1) * page_size, page_size)
    total_pages = math.ceil(result.total_items / page_size)
    effective_page = page

    if total_pages and page > total_pages:
        effective_page = total_pages
        result = fetch((total_pages - 1) * page_size, page_size)

    return PagedResult(
        items=result.items,
        page=effective_page,
        page_size=page_size,
        total_items=result.total_items,
        total_pages=total_pages,
    )
