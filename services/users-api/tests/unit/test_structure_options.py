"""Corte da estrutura ativa pelo alcance (SPEC-019, T005).

Tabela do research D6 e regras 1 a 6 de data-model.md, secao 4; hierarquia da secao 5.
"""

from __future__ import annotations

import pytest

from users_api.domain.scope import Reach
from users_api.domain.structure_options import (
    ActiveJobTitle,
    ActiveProperty,
    ActiveSector,
    ActiveStructure,
    StructureOptions,
    build_structure_options,
    descendant_job_title_ids,
)
from users_api.domain.user_query import OfficialLinkIds

# Hierarquia: gerente > supervisor > recepcionista; gerente > camareira; manobrista no topo.
TREE = ActiveStructure(
    properties=(
        ActiveProperty("p-batel", "Hotel Batel", "hotel"),
        ActiveProperty("p-centro", "Hotel Centro", "hotel"),
        ActiveProperty("p-sede", "Sede", "headquarters"),
    ),
    property_type_sectors={
        "hotel": ("s-gov", "s-rec"),
        "headquarters": ("s-fin",),
    },
    sectors=(
        ActiveSector("s-fin", "Financeiro", ()),
        ActiveSector("s-gov", "Governança", ("c-cam", "c-ger")),
        ActiveSector("s-rec", "Recepção", ("c-man", "c-rec", "c-sup")),
    ),
    job_titles=(
        ActiveJobTitle("c-cam", "Camareira", "c-ger"),
        ActiveJobTitle("c-ger", "Gerente", None),
        ActiveJobTitle("c-man", "Manobrista", None),
        ActiveJobTitle("c-rec", "Recepcionista", "c-sup"),
        ActiveJobTitle("c-sup", "Supervisor", "c-ger"),
    ),
)

SUPERVISOR_IN_BATEL = OfficialLinkIds("p-batel", "s-rec", "c-sup")


def _reach(*scopes: str, link: OfficialLinkIds | None = SUPERVISOR_IN_BATEL) -> Reach:
    return Reach(unrestricted=False, link=link, scopes=frozenset(scopes))


def _shape(options: StructureOptions) -> dict[str, dict[str, list[str]]]:
    return {
        prop.id: {sector.id: [jt.id for jt in sector.job_titles] for sector in prop.sectors}
        for prop in options.properties
    }


def _fixed(options: StructureOptions) -> tuple[str | None, str | None]:
    return options.fixed_property_id, options.fixed_sector_id


# --- Regras 1, 2, 4: propriedades, setores e campos travados -----------------------------


@pytest.mark.parametrize("restrict", [True, False])
def test_SemEscopoTudoAtivoENadaTravado(restrict: bool) -> None:
    options = build_structure_options(TREE, Reach.everything(), restrict_job_titles=restrict)

    assert _fixed(options) == (None, None)
    assert _shape(options) == {
        "p-batel": {"s-gov": ["c-cam", "c-ger"], "s-rec": ["c-man", "c-rec", "c-sup"]},
        "p-centro": {"s-gov": ["c-cam", "c-ger"], "s-rec": ["c-man", "c-rec", "c-sup"]},
        "p-sede": {"s-fin": []},
    }


def test_EscopoPropertySoAPropriedadeDoVinculoTravada() -> None:
    options = build_structure_options(TREE, _reach("property"), restrict_job_titles=False)

    assert _fixed(options) == ("p-batel", None)
    assert _shape(options) == {
        "p-batel": {"s-gov": ["c-cam", "c-ger"], "s-rec": ["c-man", "c-rec", "c-sup"]},
    }


def test_SoSectorTravaPropriedadeESetor() -> None:
    options = build_structure_options(TREE, _reach("sector"), restrict_job_titles=False)

    assert _fixed(options) == ("p-batel", "s-rec")
    assert _shape(options) == {"p-batel": {"s-rec": ["c-man", "c-rec", "c-sup"]}}


def test_PropertyESectorSomadosValemComoProperty() -> None:
    options = build_structure_options(
        TREE, _reach("property", "sector"), restrict_job_titles=False
    )

    assert _fixed(options) == ("p-batel", None)
    assert set(_shape(options)["p-batel"]) == {"s-gov", "s-rec"}


def test_ConcessaoSemEscopoPrevalece() -> None:
    # `reach_of` devolve `Reach.everything()` quando alguma concessao nao tem escopo.
    options = build_structure_options(TREE, Reach.everything(), restrict_job_titles=True)

    assert _fixed(options) == (None, None)
    assert len(options.properties) == 3


def test_PropriedadeDoVinculoInativaDeixaAListaVazia() -> None:
    link = OfficialLinkIds("p-inativa", "s-rec", "c-sup")

    options = build_structure_options(TREE, _reach("property", link=link), restrict_job_titles=False)

    assert options.properties == ()
    assert _fixed(options) == ("p-inativa", None)


def test_SetorDoVinculoForaDoTipoDaPropriedadeDeixaRamoVazio() -> None:
    link = OfficialLinkIds("p-sede", "s-rec", "c-sup")

    options = build_structure_options(TREE, _reach("sector", link=link), restrict_job_titles=False)

    assert _shape(options) == {"p-sede": {}}


def test_EscopoSemVinculoNaoAlcancaNada() -> None:
    options = build_structure_options(TREE, _reach("property", link=None), restrict_job_titles=True)

    assert options.properties == ()


# --- Regra 3 e secao 5: cargos inferiores ------------------------------------------------


def test_ComEscopoERestricaoSoCargosInferiores() -> None:
    options = build_structure_options(TREE, _reach("property"), restrict_job_titles=True)

    assert _shape(options) == {"p-batel": {"s-gov": [], "s-rec": ["c-rec"]}}


def test_RamoSemCargoNoAlcanceFicaComListaVazia() -> None:
    # Research D7: o setor de Governanca continua na arvore, sem cargos.
    options = build_structure_options(TREE, _reach("property"), restrict_job_titles=True)

    governance = next(s for s in options.properties[0].sectors if s.id == "s-gov")
    assert governance.job_titles == ()


def test_SemRestricaoNoFiltroTodosOsCargosDoSetor() -> None:
    options = build_structure_options(TREE, _reach("sector"), restrict_job_titles=False)

    assert _shape(options)["p-batel"]["s-rec"] == ["c-man", "c-rec", "c-sup"]


def test_NomesDosCargosVemDaEstrutura() -> None:
    options = build_structure_options(TREE, _reach("sector"), restrict_job_titles=False)

    names = [jt.name for jt in options.properties[0].sectors[0].job_titles]
    assert names == ["Manobrista", "Recepcionista", "Supervisor"]


def test_DescendenciaNaoIncluiOProprioCargo() -> None:
    assert descendant_job_title_ids(TREE.job_titles, "c-ger") == {"c-cam", "c-sup", "c-rec"}
    assert descendant_job_title_ids(TREE.job_titles, "c-sup") == {"c-rec"}
    assert descendant_job_title_ids(TREE.job_titles, "c-rec") == frozenset()


def test_CicloNaoEntraEmLaco() -> None:
    cycle = (
        ActiveJobTitle("a", "A", "b"),
        ActiveJobTitle("b", "B", "a"),
        ActiveJobTitle("c", "C", "a"),
    )

    assert descendant_job_title_ids(cycle, "a") == {"b", "c"}
    assert descendant_job_title_ids(cycle, "x") == frozenset()
