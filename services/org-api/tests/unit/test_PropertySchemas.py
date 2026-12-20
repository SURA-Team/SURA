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
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.database import PropertyModel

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
        "managers": [{"id": "user-10", "primary": True}],
    }
    body.update(overrides)
    return body


def test_PropertyInputConverteParaODominioSempreAtiva() -> None:
    """A propriedade nasce Ativa, sem escolher a situacao (ADR-037; SPEC-005, cenario 1)."""

    data = PropertyInput.model_validate(_body()).to_domain()

    assert data.type is PropertyType.HOTEL
    assert data.status is PropertyStatus.ACTIVE
    assert data.state_code == "PR"
    assert data.managers == (PropertyManagerAssignment("user-10", primary=True),)


@pytest.mark.parametrize(
    "field",
    [
        "name",
        "document",
        "type",
        "zipCode",
        "stateCode",
        "city",
        "addressLine",
        "managers",
    ],
)
def test_PropertyInputExigeOsCamposObrigatorios(field: str) -> None:
    """O responsavel tambem e obrigatorio no cadastro (`RN-ORG-198`)."""

    body = _body()
    del body[field]

    with pytest.raises(ValidationError) as error:
        PropertyInput.model_validate(body)

    assert [item["loc"] for item in error.value.errors()] == [(field,)]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("document", "4690519300012"),
        ("document", "46905193000121"),
        ("stateCode", "XX"),
        ("type", "hostel"),
        ("managers", [{"id": ""}]),
        ("managers", [{"id": "user-10", "extra": 1}]),
        ("email", "sem-arroba"),
        ("name", "   "),
    ],
)
def test_PropertyInputRecusaValorInvalido(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(**{field: value}))


# CNPJ da propriedade (SPEC-021, historia 1, cenarios 1, 3 e 5)

_SCHEMAS = [PropertyInput, PropertyUpdateInput]


def _schema_body(schema: type[PropertyUpdateInput], **overrides: Any) -> dict[str, Any]:
    body = _body(**overrides)
    if schema is PropertyUpdateInput:
        del body["type"]
    return body


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize(
    ("document", "stored"),
    [
        ("46905193000120", "46905193000120"),
        ("46.905.193/0001-20", "46905193000120"),
        ("12ABC34501DE35", "12ABC34501DE35"),
        ("12.abc.345/01de-35", "12ABC34501DE35"),
    ],
)
def test_CnpjValidoEGravadoSemMascaraEEmMaiusculas(
    schema: type[PropertyUpdateInput], document: str, stored: str
) -> None:
    data = schema.model_validate(_schema_body(schema, document=document)).to_domain()

    assert data.document == stored


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize(
    ("document", "reason"),
    [
        ("46905193000121", "invalid_check_digit"),
        ("11111111111111", "invalid_check_digit"),
        ("12ABC34501DE36", "invalid_check_digit"),
        ("4690519300012", "invalid_format"),
        ("12ABC34501DEA5", "invalid_format"),
    ],
)
def test_CnpjInvalidoERecusadoComOMotivo(
    schema: type[PropertyUpdateInput], document: str, reason: str
) -> None:
    with pytest.raises(ValidationError) as error:
        schema.model_validate(_schema_body(schema, document=document))

    [item] = error.value.errors()
    assert item["loc"] == ("document",)
    assert item["type"] == reason
    assert document not in item["msg"]


# Telefone da propriedade (SPEC-021, historia 2, cenarios 3 e 4)


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize(
    ("phone", "stored"),
    [
        ("41999998888", "41999998888"),
        ("(41) 99999-8888", "41999998888"),
        ("+55 41 99999-8888", "41999998888"),
        ("4133334444", "4133334444"),
        ("(41) 3333-4444", "4133334444"),
    ],
)
def test_TelefoneValidoEGravadoSoComOsDigitos(
    schema: type[PropertyUpdateInput], phone: str, stored: str
) -> None:
    data = schema.model_validate(_schema_body(schema, phone=phone)).to_domain()

    assert data.phone == stored


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize("phone", [None, "", "   "])
def test_TelefoneVazioOuAusenteNaoEValidado(
    schema: type[PropertyUpdateInput], phone: str | None
) -> None:
    body = _schema_body(schema)
    if phone is not None:
        body["phone"] = phone

    assert schema.model_validate(body).to_domain().phone is None


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize(
    ("phone", "reason"),
    [
        ("41899998888", "invalid_format"),
        ("5541999998888", "invalid_format"),
        ("+1 415 555 0100", "invalid_format"),
        ("20999998888", "invalid_area_code"),
    ],
)
def test_TelefoneInvalidoERecusadoComOMotivo(
    schema: type[PropertyUpdateInput], phone: str, reason: str
) -> None:
    with pytest.raises(ValidationError) as error:
        schema.model_validate(_schema_body(schema, phone=phone))

    [item] = error.value.errors()
    assert item["loc"] == ("phone",)
    assert item["type"] == reason
    assert phone not in item["msg"]


# CEP da propriedade (SPEC-021, historia 3, cenarios 1, 4 e 5)


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize(
    ("zip_code", "stored"),
    [
        ("80010000", "80010000"),
        ("80010-000", "80010000"),
        ("80.010-000", "80010000"),
        (" 80010-000 ", "80010000"),
        ("00000000", "00000000"),
    ],
)
def test_CepValidoEGravadoComOs8Digitos(
    schema: type[PropertyUpdateInput], zip_code: str, stored: str
) -> None:
    data = schema.model_validate(_schema_body(schema, zipCode=zip_code)).to_domain()

    assert data.zip_code == stored


@pytest.mark.parametrize("schema", _SCHEMAS)
@pytest.mark.parametrize("zip_code", ["8001000", "800100000", "8001A000", "", "   "])
def test_CepInvalidoERecusadoPorFormato(schema: type[PropertyUpdateInput], zip_code: str) -> None:
    with pytest.raises(ValidationError) as error:
        schema.model_validate(_schema_body(schema, zipCode=zip_code))

    [item] = error.value.errors()
    assert item["loc"] == ("zipCode",)
    assert item["type"] == "invalid_format"


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("name", 255),
        ("city", 255),
        ("addressLine", 500),
        ("photoFileId", 64),
        ("photoDescription", 500),
    ],
)
def test_PropertyInputRecusaValorAcimaDoTamanhoDaColuna(field: str, limit: int) -> None:
    # O telefone e o CEP ficam de fora: com o formato da SPEC-021, o valor gravado tem no
    # maximo 11 e 8 digitos, e o limite da coluna vale sobre o valor ja normalizado.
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


def test_PropertyUpdateInputConverteParaOsDadosDeEdicaoSemTipoNemSituacao() -> None:
    body = _body()
    del body["type"]

    changes = PropertyUpdateInput.model_validate(body).to_domain()

    assert isinstance(changes, PropertyUpdate)
    assert "status" not in PropertyUpdate.__dataclass_fields__
    assert changes.state_code == "PR"


@pytest.mark.parametrize("schema", [PropertyInput, PropertyUpdateInput])
@pytest.mark.parametrize("status", ["active", "implementation", "inactive"])
def test_CadastroEEdicaoRecusamStatusComoCampoDesconhecido(
    schema: type[PropertyUpdateInput], status: str
) -> None:
    """A situacao muda so por inativar e reativar (ADR-037; SPEC-005, cenario 2)."""

    body = _body(status=status)
    if schema is PropertyUpdateInput:
        del body["type"]

    with pytest.raises(ValidationError) as error:
        schema.model_validate(body)

    assert [(item["loc"], item["type"]) for item in error.value.errors()] == [
        (("status",), "extra_forbidden")
    ]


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
        "managerId": "user-10",
        "managers": [{"id": "user-10", "primary": True}],
        # Indisponivel e nulo, e nao omitido (SPEC-011, FR-010).
        "collaboratorsCount": None,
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


# Responsaveis da propriedade (SPEC-013, T016; research D1)


def test_PropertyInputRecusaOManagerIdAntigo() -> None:
    with pytest.raises(ValidationError) as error:
        PropertyInput.model_validate(_body(managerId="user-10"))

    assert [item["loc"] for item in error.value.errors()] == [("managerId",)]


@pytest.mark.parametrize("schema", [PropertyInput, PropertyUpdateInput])
def test_ManagersConverteParaODominioNaOrdemInformada(schema: type) -> None:
    body = _body(managers=[{"id": "user-20"}, {"id": "user-10", "primary": True}])
    if schema is PropertyUpdateInput:
        del body["type"]

    data = schema.model_validate(body).to_domain()

    assert data.managers == (
        PropertyManagerAssignment("user-20", primary=False),
        PropertyManagerAssignment("user-10", primary=True),
    )


def test_PropertyUpdateInputSemManagersViraListaVazia() -> None:
    body = _body()
    del body["type"], body["managers"]

    assert PropertyUpdateInput.model_validate(body).to_domain().managers == ()


def test_IdDoResponsavelAceitaAte64Caracteres() -> None:
    PropertyInput.model_validate(_body(managers=[{"id": "a" * 64}]))

    with pytest.raises(ValidationError):
        PropertyInput.model_validate(_body(managers=[{"id": "a" * 65}]))


def test_PresentPropertyTrazOsNomesDosResponsaveisEOPrincipalNoManagerName() -> None:
    data = PropertyInput.model_validate(
        _body(managers=[{"id": "user-10", "primary": True}, {"id": "user-20"}])
    ).to_domain()
    view = PropertyView(
        property=Property(
            property_id="p-1", code="PRO-0001", data=data, created_at=NOW, updated_at=NOW
        ),
        collaborators_count=None,
        manager_names={"user-10": "Ana Prado"},
    )

    body = present_property(view)

    assert body["managers"] == [
        {"id": "user-10", "name": "Ana Prado", "primary": True},
        {"id": "user-20", "primary": False},
    ]
    assert body["managerId"] == "user-10"
    assert body["managerName"] == "Ana Prado"


def test_PresentPropertyInativaNaoTrazResponsaveis() -> None:
    data = PropertyInput.model_validate(_body(managers=[{"id": "user-10"}])).to_domain()
    inactive = Property(
        property_id="p-1", code="PRO-0001", data=data, created_at=NOW, updated_at=NOW
    ).inactivate(updated_at=NOW)

    body = present_property(PropertyView(property=inactive, collaborators_count=0))

    assert "managers" not in body
    assert "managerId" not in body
    assert "managerName" not in body
