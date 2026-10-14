from __future__ import annotations

from org_api.infrastructure.repositories import EmptyJobTitleCatalog


def test_CatalogoVazioNaoResolveNenhumCargo() -> None:
    assert EmptyJobTitleCatalog().find_by_ids(("job-title-receptionist",)) == {}


def test_CatalogoVazioAceitaListaVazia() -> None:
    assert EmptyJobTitleCatalog().find_by_ids(()) == {}
