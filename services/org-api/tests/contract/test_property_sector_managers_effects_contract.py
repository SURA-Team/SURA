"""Efeitos em outras operacoes sobre a lista de responsaveis do setor na propriedade
(SPEC-009, T035; research D7 e D10): `inactivateProperty` encerra os responsaveis dos
setores da propriedade, e `replacePropertyTypeSectors` encerra os do setor retirado, nas
propriedades do tipo, com o evento `PropertySectorManagersEnded`."""

from __future__ import annotations

from property_contract_support import (
    READER_TOKEN,
    TYPE_SECTORS_TOKEN,
    ContractContext,
)
from property_sector_contract_support import (
    OTHER_DOCUMENT,
    SectorSetup,
    create_sector,
    link_to_type,
    seed_managers,
    setup_sector,
)

from org_api.domain.audit import AuditAction
from org_api.domain.property import PropertyType


def _ended_events(api: ContractContext) -> list:  # type: ignore[type-arg]
    return [
        event
        for event in api.audit.list_events()
        if event.action is AuditAction.PROPERTY_SECTOR_MANAGERS_ENDED
    ]


def _replace_type_sectors(api: ContractContext, *sector_ids: str):  # type: ignore[no-untyped-def]
    current = api.type_sectors.get(PropertyType.HOTEL)
    return api.raw_client.put(
        "/api/v1/property-types/hotel/sectors",
        json={"sectorIds": list(sector_ids)},
        headers={**api.headers(TYPE_SECTORS_TOKEN), "If-Match": f'"v{current.version}"'},
    )


def test_InativacaoEncerraOsResponsaveisDeTodosOsSetores(api: ContractContext) -> None:
    reception = setup_sector(api)
    housekeeping = SectorSetup(reception.property_id, create_sector(api, "Governança"))
    link_to_type(api, housekeeping.sector_id)
    seed_managers(api, reception, ("user-21", True), ("user-22", False))
    seed_managers(api, housekeeping, ("user-31", True))

    response = api.client.post(
        f"/api/v1/properties/{reception.property_id}/inactivate", headers=api.headers()
    )

    assert response.status_code == 200, response.text
    assert api.sector_managers.get(*reception.pair).managers == ()
    assert api.sector_managers.get(*reception.pair).version == 3
    assert api.sector_managers.get(*housekeeping.pair).managers == ()
    events = _ended_events(api)
    assert {event.metadata["sectorId"] for event in events} == {
        reception.sector_id,
        housekeeping.sector_id,
    }
    first = next(event for event in events if event.metadata["sectorId"] == reception.sector_id)
    assert first.user_id == "admin-1"
    assert first.metadata == {
        "propertyId": reception.property_id,
        "sectorId": reception.sector_id,
        "addedUserIds": [],
        "removedUserIds": ["user-21", "user-22"],
        "previousPrimaryUserId": "user-21",
        "newPrimaryUserId": None,
        "version": 3,
        "reason": "propertyInactivated",
    }
    # O detalhe da propriedade inativa nao tem responsavel nem referencia.
    detail = api.raw_client.get(reception.detail_url, headers=api.headers(READER_TOKEN))
    assert detail.json()["data"]["managers"] == []
    assert detail.json()["data"]["reference"] == {"source": "property"}


def test_InativacaoSemResponsaveisDeSetorNaoGeraEvento(api: ContractContext) -> None:
    setup = setup_sector(api)

    api.client.post(f"/api/v1/properties/{setup.property_id}/inactivate", headers=api.headers())

    assert _ended_events(api) == []
    assert api.sector_managers.get(*setup.pair).version == 1


def test_ReativacaoNaoDevolveOsResponsaveis(api: ContractContext) -> None:
    setup = setup_sector(api)
    seed_managers(api, setup, ("user-21", True))
    api.client.post(f"/api/v1/properties/{setup.property_id}/inactivate", headers=api.headers())

    reactivated = api.client.post(
        f"/api/v1/properties/{setup.property_id}/activate",
        json={"managers": [{"id": "user-10", "primary": True}]},
        headers={**api.headers(), "If-Match": f'"v{api.repository.get_by_id(setup.property_id).version}"'},
    )

    assert reactivated.status_code == 200, reactivated.text
    assert api.sector_managers.get(*setup.pair).managers == ()


def test_RetiradaDoSetorDoTipoEncerraOsResponsaveisNasPropriedadesDoTipo(
    api: ContractContext,
) -> None:
    reception = setup_sector(api)
    finance = create_sector(api, "Financeiro")
    link_to_type(api, finance)
    other_property = api.create(name="Rede Andrade Litoral", document=OTHER_DOCUMENT)["id"]
    other = SectorSetup(other_property, reception.sector_id)
    kept = SectorSetup(reception.property_id, finance)
    seed_managers(api, reception, ("user-21", True))
    seed_managers(api, other, ("user-41", True), ("user-42", False))
    seed_managers(api, kept, ("user-51", True))

    response = _replace_type_sectors(api, finance)

    assert response.status_code == 200, response.text
    assert api.sector_managers.get(*reception.pair).managers == ()
    assert api.sector_managers.get(*other.pair).managers == ()
    # O setor que continua no tipo mantem a lista.
    assert [m.user_id for m in api.sector_managers.get(*kept.pair).managers] == ["user-51"]
    events = _ended_events(api)
    assert sorted(event.metadata["propertyId"] for event in events) == sorted(
        [reception.property_id, other_property]
    )
    assert {event.metadata["reason"] for event in events} == {"sectorRemovedFromType"}
    assert {event.user_id for event in events} == {"admin-tipos-1"}
    # Fora do tipo, o setor deixa de existir na propriedade (caso de borda).
    detail = api.raw_client.get(reception.detail_url, headers=api.headers(READER_TOKEN))
    assert detail.status_code == 404
    assert detail.json()["error"]["code"] == "SECTOR_NOT_FOUND"


def test_SetorQueVoltaAoTipoComecaSemResponsavel(api: ContractContext) -> None:
    setup = setup_sector(api)
    seed_managers(api, setup, ("user-21", True))
    _replace_type_sectors(api)

    _replace_type_sectors(api, setup.sector_id)

    detail = api.raw_client.get(setup.detail_url, headers=api.headers(READER_TOKEN))
    assert detail.status_code == 200
    assert detail.json()["data"]["managers"] == []
    # A versao subiu no encerramento: um ETag lido antes nao serve mais.
    assert detail.headers["ETag"] == '"v3"'


def test_SoAcrescentarSetoresNaoEncerraNada(api: ContractContext) -> None:
    setup = setup_sector(api)
    seed_managers(api, setup, ("user-21", True))
    finance = create_sector(api, "Financeiro")

    response = _replace_type_sectors(api, setup.sector_id, finance)

    assert response.status_code == 200, response.text
    assert _ended_events(api) == []
    assert api.sector_managers.get(*setup.pair).version == 2
