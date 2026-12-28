"""Retirada de setor do tipo conferida no Servico de Usuarios (TASK-USER-012, ADR-017).

Usa a ligacao real do `org-api` (inspetor, cliente HTTP, timeout, retentativa e circuit
breaker), com o Servico de Usuarios simulado no transporte HTTP conforme
`countSectorUserLinks`. Os nomes citam o criterio de aceite da TASK-USER-012 que comprovam
(CA5 a CA8). Pelo ADR-021, a verificacao contra o servico real esta descrita no pull request.
"""

from __future__ import annotations

from datetime import UTC, datetime

from structure_integration_support import IntegrationContext

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType


def _property(
    integ: IntegrationContext,
    property_id: str,
    name: str,
    property_type: PropertyType = PropertyType.HOTEL,
    *,
    inactive: bool = False,
) -> None:
    now = datetime(2026, 10, 22, tzinfo=UTC)
    integ.properties.save(
        Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=PropertyData(
                name=name,
                document=f"111111110001{len(integ.properties.list_by_type(property_type)):02d}",
                type=property_type,
                status=PropertyStatus.INACTIVE if inactive else PropertyStatus.ACTIVE,
                state_code="PR",
                city="Curitiba",
                zip_code="80000100",
                address_line="Rua A, 1",
            ),
            created_at=now,
            updated_at=now,
        ), NO_HISTORY
    )


def _type_sectors(integ: IntegrationContext, property_type: str = "hotel") -> list[str]:
    response = integ.client.get(
        f"/api/v1/property-types/{property_type}/sectors", headers=integ.headers
    )
    return [sector["id"] for sector in response.json()["data"]["sectors"]]


def _setup(integ: IntegrationContext) -> tuple[str, str]:
    """Hotel com Recepcao e Cozinha vinculados e duas propriedades do tipo."""

    reception = integ.create_sector("Recepção")["id"]
    kitchen = integ.create_sector("Cozinha")["id"]
    _property(integ, "property-1", "Hotel Centro")
    _property(integ, "property-2", "Hotel Praia")
    _property(integ, "sede-1", "Sede Curitiba", PropertyType.HEADQUARTERS)
    assert integ.replace_type_sectors("hotel", [reception, kitchen]).status_code == 200
    integ.users.requests.clear()

    return reception, kitchen


def test_CA5_RetiradaDeSetorComUsuariosRetorna409ENadaMuda(
    integ: IntegrationContext,
) -> None:
    """SPEC-010, cenarios 1.5 e 1.8: so as propriedades com usuarios ativos aparecem, e o
    total de convites soma tambem os das que nao impediram (ADR-052)."""

    reception, kitchen = _setup(integ)
    integ.users.counts[(reception, "property-2")] = (12, 1)
    integ.users.counts[(reception, "property-1")] = (0, 4)
    integ.users.counts[(kitchen, "property-1")] = (3, 0)
    events = len(integ.audit.list_events())

    response = integ.replace_type_sectors("hotel", [])

    assert response.status_code == 409
    assert response.json() == {
        "success": False,
        "error": {
            "code": "SECTOR_HAS_LINKED_USERS",
            "message": "O setor possui colaboradores vinculados em propriedades do tipo.",
            "details": {
                "sectors": [
                    {
                        "id": reception,
                        "name": "Recepção",
                        "properties": [
                            {
                                "id": "property-2",
                                "name": "Hotel Praia",
                                "linkedUsersCount": 12,
                                "effects": {"pendingInvitationsCount": 1},
                            }
                        ],
                    },
                    {
                        "id": kitchen,
                        "name": "Cozinha",
                        "properties": [
                            {
                                "id": "property-1",
                                "name": "Hotel Centro",
                                "linkedUsersCount": 3,
                                "effects": {"pendingInvitationsCount": 0},
                            }
                        ],
                    },
                ],
                "effects": {"pendingInvitationsCount": 5},
            },
        },
    }
    assert _type_sectors(integ) == [reception, kitchen]
    assert len(integ.audit.list_events()) == events


def test_CA5_ConsultaOsSetoresRetiradosEmTodasAsPropriedadesDoTipoComTokenECorrelacao(
    integ: IntegrationContext,
) -> None:
    reception, kitchen = _setup(integ)
    _property(integ, "property-3", "Hotel Antigo", inactive=True)

    response = integ.client.put(
        "/api/v1/property-types/hotel/sectors",
        json={"sectorIds": [kitchen]},
        headers={
            **integ.headers,
            "If-Match": integ.client.get(
                "/api/v1/property-types/hotel/sectors", headers=integ.headers
            ).headers["ETag"],
            "X-Correlation-ID": "corr-retirada",
        },
    )

    assert response.status_code == 200
    # Uma contagem e, sem impedimento, o cancelamento dos convites (SPEC-010, D1).
    request, cancellation = integ.users.requests
    assert cancellation.url.path == "/api/v1/users/invitations/pending-cancellations"
    assert request.url.path == "/api/v1/users/sector-link-counts"
    assert request.url.params.get_list("sectorId") == [reception]
    # Todas as propriedades do tipo, inclusive a inativa; nenhuma de outro tipo.
    assert sorted(request.url.params.get_list("propertyId")) == [
        "property-1",
        "property-2",
        "property-3",
    ]
    assert request.headers["Authorization"] == "Bearer token-admin"
    assert request.headers["X-Correlation-ID"] == "corr-retirada"


def test_RetiradaDeSetorSoComConvitesNaoEBloqueada(integ: IntegrationContext) -> None:
    """SPEC-010, cenario 1.5: o convite nao impede a retirada (ADR-052)."""

    reception, kitchen = _setup(integ)
    integ.users.counts[(reception, "property-1")] = (0, 2)

    response = integ.replace_type_sectors("hotel", [kitchen])

    assert response.status_code == 200
    assert _type_sectors(integ) == [kitchen]


def test_CA6_RetiradaSoDeSetoresSemUsuariosNemConvitesEAplicada(
    integ: IntegrationContext,
) -> None:
    reception, kitchen = _setup(integ)
    # Vinculo em propriedade de outro tipo nao bloqueia a retirada do hotel.
    integ.users.counts[(reception, "sede-1")] = (5, 0)
    integ.users.counts[(kitchen, "property-1")] = (3, 0)

    response = integ.replace_type_sectors("hotel", [kitchen])

    assert response.status_code == 200
    assert _type_sectors(integ) == [kitchen]
    # Uma contagem e o cancelamento dos convites (SPEC-010, D1).
    assert [request.method for request in integ.users.requests] == ["GET", "POST"]


def test_CA7_ServicoDeUsuariosForaDoArNaRetiradaRetorna503ENadaMuda(
    integ: IntegrationContext,
) -> None:
    reception, kitchen = _setup(integ)
    integ.users.down = True
    events = len(integ.audit.list_events())

    response = integ.replace_type_sectors("hotel", [kitchen])

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert _type_sectors(integ) == [reception, kitchen]
    assert len(integ.audit.list_events()) == events


def test_CA7_ServicoDeUsuariosRespondendoErroNaRetiradaRetorna503(
    integ: IntegrationContext,
) -> None:
    reception, kitchen = _setup(integ)
    integ.users.status_code = 500

    response = integ.replace_type_sectors("hotel", [reception])

    assert response.status_code == 503
    assert _type_sectors(integ) == [reception, kitchen]


def test_CA8_ServicoDeUsuariosForaDoArNaoImpedeSoAcrescentarSetores(
    integ: IntegrationContext,
) -> None:
    reception, kitchen = _setup(integ)
    finance = integ.create_sector("Financeiro")["id"]
    integ.users.down = True

    response = integ.replace_type_sectors("hotel", [reception, kitchen, finance])

    assert response.status_code == 200
    assert _type_sectors(integ) == [reception, kitchen, finance]
    assert integ.users.requests == []


def test_TipoSemPropriedadesRetiraSemConsultarOServicoDeUsuarios(
    integ: IntegrationContext,
) -> None:
    sector = integ.create_sector("Recepção")["id"]
    assert integ.replace_type_sectors("headquarters", [sector]).status_code == 200
    integ.users.down = True

    response = integ.replace_type_sectors("headquarters", [])

    assert response.status_code == 200
    assert integ.users.requests == []
