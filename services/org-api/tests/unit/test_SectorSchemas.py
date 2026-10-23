from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from org_api.api.schemas.sector import SectorInput, SectorListQuery
from org_api.api.sector_presenters import present_sector
from org_api.application.sector_service import SectorView
from org_api.domain.sector import Sector, SectorType

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"name": "Recepção", "type": "operational"}
    body.update(overrides)
    return body


def test_SectorInputAceitaOCorpoDoContrato() -> None:
    parsed = SectorInput.model_validate(_body())

    assert parsed.name == "Recepção"
    assert parsed.type is SectorType.OPERATIONAL


@pytest.mark.parametrize("job_title_ids", [[], ["job-title-receptionist"]])
def test_SectorInputRecusaJobTitleIdsComoCampoDesconhecido(job_title_ids: list[str]) -> None:
    # TASK-ORG-021: o cadastro nao aceita cargos, nem mesmo uma lista vazia.
    with pytest.raises(ValidationError) as error:
        SectorInput.model_validate(_body(jobTitleIds=job_title_ids))

    assert error.value.errors()[0]["type"] == "extra_forbidden"


def test_SectorInputJuntaEspacosRepetidosDoNome() -> None:
    assert SectorInput.model_validate(_body(name="  Alimentos   e  Bebidas ")).name == (
        "Alimentos e Bebidas"
    )


@pytest.mark.parametrize("field", ["name", "type"])
def test_SectorInputExigeOsCamposObrigatoriosDoContrato(field: str) -> None:
    body = _body()
    del body[field]

    with pytest.raises(ValidationError):
        SectorInput.model_validate(body)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "   "),
        ("name", "a" * 256),
        ("type", "hotel"),
    ],
)
def test_SectorInputRecusaValorInvalido(field: str, value: Any) -> None:
    with pytest.raises(ValidationError):
        SectorInput.model_validate(_body(**{field: value}))


def test_SectorInputRecusaNomeCujaFormaDeComparacaoPassaDoLimite() -> None:
    # "ß" vira "ss" na comparacao: 200 caracteres viram 400 em normalized_name.
    with pytest.raises(ValidationError):
        SectorInput.model_validate(_body(name="ß" * 200))


def test_SectorInputRecusaCampoDesconhecido() -> None:
    with pytest.raises(ValidationError):
        SectorInput.model_validate(_body(presence=["hotels"]))


def test_SectorListQueryUsaPadroesERecusaParametroDesconhecido() -> None:
    defaults = SectorListQuery.model_validate({}).model_dump(mode="json")

    assert defaults == {
        "page": 1,
        "pageSize": 20,
        "sortBy": "name",
        "sortOrder": "asc",
        "status": None,
        "search": None,
        "presence": None,
        "type": None,
    }

    for unsupported in ({"desconhecido": "x"}, {"presence": "casas"}):
        with pytest.raises(ValidationError):
            SectorListQuery.model_validate(unsupported)


def test_PresentSectorMontaOSchemaSectorSemCargos() -> None:
    view = SectorView(
        sector=Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-sector-1"),
        collaborators_count=7,
    )

    # TASK-ORG-021: `jobTitles` nao faz parte de `Sector`.
    assert present_sector(view) == {
        "id": "sector-1",
        "code": "SET-sector-1",
        "name": "Recepção",
        "type": "operational",
        "presence": [],
        "propertiesCount": 0,
        "collaboratorsCount": 7,
        "status": "active",
    }


def test_PresentSectorMandaCollaboratorsCountNullSemAContagem() -> None:
    """TASK-ORG-026: com o Servico de Usuarios fora do ar, o campo vem null, nao omitido."""

    view = SectorView(
        sector=Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-sector-1"),
    )

    body = present_sector(view)

    assert "collaboratorsCount" in body
    assert body["collaboratorsCount"] is None
