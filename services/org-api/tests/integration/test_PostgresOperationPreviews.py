"""As consultas previas nao esperam a trava da acao, num PostgreSQL de verdade (SPEC-010, D6).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest
from postgres_structure_support import ADMIN, WAIT_SECONDS, Structure

from org_api.domain.operation_impact import OperationImpact
from org_api.domain.property import PropertyType

pytestmark = pytest.mark.skipif(
    not os.environ.get("ORG_TEST_POSTGRES_URL"),
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

# Acao e consulta previa do mesmo registro.
PAIRS: dict[
    str, tuple[Callable[[Structure], object], Callable[[Structure], OperationImpact]]
] = {
    "inactivateProperty": (
        lambda s: s.property_service.inactivate(ADMIN, "p-1", expected_version=1),
        lambda s: s.property_service.preview_inactivation(ADMIN, "p-1"),
    ),
    "inactivateSector": (
        lambda s: s.sector_service.inactivate(ADMIN, "s-1", expected_version=1),
        lambda s: s.sector_service.preview_inactivation(ADMIN, "s-1"),
    ),
    "inactivateJobTitle": (
        lambda s: s.job_title_service.inactivate(ADMIN, "c-3"),
        lambda s: s.job_title_service.preview_inactivation(ADMIN, "c-3"),
    ),
    "replacePropertyTypeSectors": (
        lambda s: s.type_service.replace(ADMIN, PropertyType.HOTEL, [], 2),
        lambda s: s.type_service.preview_removal(ADMIN, PropertyType.HOTEL, ["s-2"]),
    ),
    "replaceSectorJobTitles": (
        lambda s: s.list_service.replace(ADMIN, "s-2", ["c-2"], 2),
        lambda s: s.list_service.preview_removal(ADMIN, "s-2", ["c-1"]),
    ),
}


@pytest.mark.parametrize("name", PAIRS)
def test_AConsultaPreviaRespondeNoMeioDaTransacaoDaAcao(structure: Structure, name: str) -> None:
    action, preview = PAIRS[name]
    seen: list[OperationImpact] = []

    with ThreadPoolExecutor(max_workers=1) as pool:

        def during() -> None:
            seen.append(pool.submit(preview, structure).result(timeout=WAIT_SECONDS))

        structure.canceller.during = during
        action(structure)

    assert [impact.blocked for impact in seen] == [False]
