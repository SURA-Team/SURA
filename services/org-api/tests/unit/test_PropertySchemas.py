from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from org_api.api.presenters import present_property
from org_api.api.schemas.property import PropertyInput, PropertyListQuery
from org_api.application.property_service import PropertyView
from org_api.domain.property import Property, PropertyStatus, PropertyType

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": "Rede Andrade Curitiba",
        "document": "46905193000120",
        "type": "hotel",
        "zipCode": "80000100",
        "stateCode": "pr",
        "city": "Curitiba",
        "addressLine": "Avenida Central, 120 — Centro",
    }
    body.update(overrides)
    return body


def test_PropertyInputConverteParaODominioComSituacaoAtivaPorPadrao() -> None:
    data = PropertyInput.model_validate(_body()).to_domain()

    assert data.type is PropertyType.HOTEL
    assert data.status is PropertyStatus.ACTIVE
    assert data.state_code == "PR"


@pytest.mark.parametrize(
    "field",
    ["name", "document", "type", "zipCode", "stateCode", "city", "addressLine"],
)
def test_PropertyInputExigeOsCamposObrigatorios(field: str) -> None:
    body = _body()
    del body[field]

    with pytest.raises(ValidationError):
        PropertyInput.model_validate(body)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("document", "46.905.193/0001-20"),
        ("document", "4690519300012"),
        ("stateCode", "XX"),
        ("type", "hostel"),
        ("status", "suspended"),
        ("email", "sem-arroba"),
        ("name", "   "),
    ],
)
def test_PropertyInputRecusaValorInvalido(field: str, value: str) -> None:
    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(**{field: value}))


def test_PropertyInputRecusaCampoDesconhecido() -> None:
    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(code="INT-01"))


def test_PropertyListQueryUsaPadroesERecusaParametroDesconhecido() -> None:
    assert PropertyListQuery.model_validate({}).model_dump() == {"page": 1, "pageSize": 20}

    with pytest.raises(ValidationError):
        PropertyListQuery.model_validate({"search": "curitiba"})

    with pytest.raises(ValidationError):
        PropertyListQuery.model_validate({"page": 0})


def test_PresentPropertyMontaOSchemaPropertyEOmiteOpcionaisVazios() -> None:
    data = PropertyInput.model_validate(_body(managerId="user-10")).to_domain()
    view = PropertyView(
        property=Property(property_id="p-1", data=data, created_at=NOW, updated_at=NOW),
        collaborators_count=None,
    )

    body = present_property(view)

    assert body == {
        "id": "p-1",
        "name": "Rede Andrade Curitiba",
        "document": "46905193000120",
        "status": "active",
        "type": "hotel",
        "region": "south",
        "city": "Curitiba",
        "state": "Paraná",
        "stateCode": "PR",
        "zipCode": "80000100",
        "addressLine": "Avenida Central, 120 — Centro",
        "jobTitlesCount": 0,
        "managerId": "user-10",
    }


def test_PresentPropertyIncluiAContagemQuandoConhecida() -> None:
    data = PropertyInput.model_validate(_body()).to_domain()
    view = PropertyView(
        property=Property(property_id="p-1", data=data, created_at=NOW, updated_at=NOW),
        collaborators_count=3,
    )

    assert present_property(view)["collaboratorsCount"] == 3
