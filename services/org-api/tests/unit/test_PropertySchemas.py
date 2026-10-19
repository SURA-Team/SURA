from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from org_api.api.presenters import present_property
from org_api.api.schemas.property import (
    PropertyInput,
    PropertyListQuery,
    PropertyUpdateInput,
)
from org_api.application.property_service import PropertyView
from org_api.domain.property import (
    Property,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
)
from org_api.infrastructure.database import PropertyModel

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": "Rede Andrade Curitiba",
        "document": "46905193000120",
        "type": "hotel",
        "status": "active",
        "zipCode": "80000100",
        "stateCode": "pr",
        "city": "Curitiba",
        "addressLine": "Avenida Central, 120 — Centro",
        "managerId": "user-10",
    }
    body.update(overrides)
    return body


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_PropertyInputConverteParaODominioComASituacaoInformada(status: PropertyStatus) -> None:
    data = PropertyInput.model_validate(_body(status=status.value)).to_domain()

    assert data.type is PropertyType.HOTEL
    assert data.status is status
    assert data.state_code == "PR"
    assert data.manager_id == "user-10"


@pytest.mark.parametrize(
    "field",
    [
        "name",
        "document",
        "type",
        "status",
        "zipCode",
        "stateCode",
        "city",
        "addressLine",
        "managerId",
    ],
)
def test_PropertyInputExigeOsCamposObrigatorios(field: str) -> None:
    """Situacao e responsavel tambem sao obrigatorios no cadastro (`RN-ORG-198`)."""

    body = _body()
    del body[field]

    with pytest.raises(ValidationError) as error:
        PropertyInput.model_validate(body)

    assert [item["loc"] for item in error.value.errors()] == [(field,)]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("document", "46.905.193/0001-20"),
        ("document", "4690519300012"),
        ("stateCode", "XX"),
        ("type", "hostel"),
        ("status", "suspended"),
        ("status", "inactive"),
        ("managerId", ""),
        ("email", "sem-arroba"),
        ("name", "   "),
    ],
)
def test_PropertyInputRecusaValorInvalido(field: str, value: str) -> None:
    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(**{field: value}))


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("name", 255),
        ("zipCode", 16),
        ("city", 255),
        ("addressLine", 500),
        ("managerId", 64),
        ("phone", 32),
        ("photoFileId", 64),
        ("photoDescription", 500),
    ],
)
def test_PropertyInputRecusaValorAcimaDoTamanhoDaColuna(field: str, limit: int) -> None:
    PropertyInput.model_validate(_body(**{field: "a" * limit}))

    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(**{field: "a" * (limit + 1)}))


def test_PropertyInputRecusaEmailAcimaDe254Caracteres() -> None:
    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(email="a" * 250 + "@x.com"))


def test_LimitesDoSchemaAcompanhamAsColunasDaTabela() -> None:
    columns = PropertyModel.__table__.columns
    fields = PropertyInput.model_fields
    pairs = {
        "name": "name",
        "zipCode": "zip_code",
        "city": "city",
        "addressLine": "address_line",
        "managerId": "manager_id",
        "phone": "phone",
        "email": "email",
        "photoFileId": "photo_file_id",
        "photoDescription": "photo_description",
        "stateCode": "state_code",
    }

    for field_name, column_name in pairs.items():
        max_lengths = [
            item.max_length for item in fields[field_name].metadata if hasattr(item, "max_length")
        ]
        assert max_lengths == [columns[column_name].type.length], field_name


def test_PropertyInputRecusaCampoDesconhecido() -> None:
    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(code="PRO-0001"))


def test_PropertyUpdateInputRecusaType() -> None:
    """O tipo e imutavel depois do cadastro (revisao de 2026-10-05 do ADR-017)."""

    with pytest.raises(ValidationError) as error:
        PropertyUpdateInput.model_validate(_body())

    assert [item["loc"] for item in error.value.errors()] == [("type",)]


def test_PropertyUpdateInputConverteParaOsDadosDeEdicaoSemTipo() -> None:
    body = _body(status="implementation")
    del body["type"]

    changes = PropertyUpdateInput.model_validate(body).to_domain()

    assert isinstance(changes, PropertyUpdate)
    assert changes.status is PropertyStatus.IMPLEMENTATION
    assert changes.state_code == "PR"


def test_PropertyUpdateInputSemSituacaoDeixaAOmissaoParaOServico() -> None:
    body = _body()
    del body["type"]
    del body["status"]

    changes = PropertyUpdateInput.model_validate(body).to_domain()

    assert changes.status is None


def test_PropertyInputTemOsCamposDaEdicaoMaisOTipo() -> None:
    assert set(PropertyInput.model_fields) - set(PropertyUpdateInput.model_fields) == {"type"}


def test_PropertyListQueryUsaPadroesERecusaParametroDesconhecido() -> None:
    defaults = PropertyListQuery.model_validate({}).model_dump(mode="json")

    assert defaults == {
        "page": 1,
        "pageSize": 20,
        "sortBy": "name",
        "sortOrder": "asc",
        "status": None,
        "search": None,
        "type": None,
        "region": None,
    }

    with pytest.raises(ValidationError):
        PropertyListQuery.model_validate({"desconhecido": "curitiba"})

    with pytest.raises(ValidationError):
        PropertyListQuery.model_validate({"page": 0})


def test_PropertyListQueryAceitaPageSizeAte100ERecusaAcima() -> None:
    assert PropertyListQuery.model_validate({"pageSize": "100"}).pageSize == 100

    with pytest.raises(ValidationError):
        PropertyListQuery.model_validate({"pageSize": "101"})


def test_PresentPropertyMontaOSchemaPropertyEOmiteOpcionaisVazios() -> None:
    data = PropertyInput.model_validate(_body()).to_domain()
    view = PropertyView(
        property=Property(
            property_id="p-1", code="PRO-0001", data=data, created_at=NOW, updated_at=NOW
        ),
        collaborators_count=None,
    )

    body = present_property(view)

    assert body == {
        "id": "p-1",
        "code": "PRO-0001",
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
        property=Property(
            property_id="p-1", code="PRO-0001", data=data, created_at=NOW, updated_at=NOW
        ),
        collaborators_count=3,
    )

    assert present_property(view)["collaboratorsCount"] == 3
