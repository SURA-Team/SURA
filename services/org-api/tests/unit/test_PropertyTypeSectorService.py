"""Vinculo atomico de setores por tipo de propriedade (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest
from history_support import history_names, history_recorder, history_summary
from invitation_cancellation_support import FakeInvitationCanceller, build_cancellations
from property_fixtures import FIXED_NOW, principal_with, property_data

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyTypeSectorRemovalBlockedError,
    UnknownSectorsError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    BlockingProperty,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_catalog import SectorRef
from org_api.application.ports.sector_link_counter import (
    SectorLinkCountUnavailableError,
)
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_READ,
    GrantedPermission,
    Principal,
)
from org_api.domain.property import Property, PropertyType
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
    InMemorySectorRepository,
    RepositorySectorCatalog,
)

SECTORS = [
    SectorRef("sector-finance", "Financeiro"),
    SectorRef("sector-reception", "Recepção"),
    SectorRef("sector-hr", "Recursos Humanos"),
    SectorRef("sector-closed", "Lavanderia", active=False),
]
ADMIN = principal_with(SECTORS_READ, PROPERTY_TYPES_SECTORS_UPDATE)


@dataclass
class FakeInspector:
    """Bloqueia a retirada dos setores definidos pelo teste."""

    blocked: dict[str, BlockedSector] = field(default_factory=dict)
    pending_invitations: int = 0
    calls: list[tuple[PropertyType, tuple[str, ...]]] = field(default_factory=list)
    unavailable: bool = False

    def inspect_removal(self, property_type, sector_ids):  # type: ignore[no-untyped-def]
        self.calls.append((property_type, tuple(sector_ids)))
        if self.unavailable:
            raise SectorLinkCountUnavailableError
        return SectorRemovalLinks(
            blocked=tuple(self.blocked[s] for s in sector_ids if s in self.blocked),
            pending_invitations_count=self.pending_invitations,
        )


@dataclass
class Context:
    service: PropertyTypeSectorService
    repository: InMemoryPropertyTypeSectorRepository
    audit: InMemoryAuditTrail
    inspector: FakeInspector


def _context() -> Context:
    repository = InMemoryPropertyTypeSectorRepository()
    audit = InMemoryAuditTrail()
    inspector = FakeInspector()
    canceller = FakeInvitationCanceller()
    service = PropertyTypeSectorService(
        repository=repository,
        sector_catalog=InMemorySectorCatalog(SECTORS),
        audit_trail=audit,
        cancellations=build_cancellations(audit, canceller),
        history_recorder=history_recorder(),
        inspector=inspector,
    )
    return Context(service, repository, audit, inspector)


def test_TipoSemVinculoDevolveListaVaziaNaVersaoUm() -> None:
    view = _context().service.get(ADMIN, PropertyType.HOTEL)

    assert (view.sectors, view.version) == ((), 1)


def test_SubstituirGravaAListaComNomesESobeAVersao() -> None:
    ctx = _context()

    view = ctx.service.replace(
        ADMIN, PropertyType.HOTEL, ["sector-finance", "sector-reception"], expected_version=1
    )

    assert [s.name for s in view.sectors] == ["Financeiro", "Recepção"]
    assert view.version == 2
    assert ctx.service.get(ADMIN, PropertyType.HOTEL) == view


def test_ListaVaziaERemoveTodosOsSetoresDoTipo() -> None:
    ctx = _context()
    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=1)

    view = ctx.service.replace(ADMIN, PropertyType.HOTEL, [], expected_version=2)

    assert (view.sectors, view.version) == ((), 3)


def test_SemIfMatchRetorna428ENadaMuda() -> None:
    ctx = _context()

    with pytest.raises(PreconditionRequiredError):
        ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=None)

    assert ctx.repository.get(PropertyType.HOTEL).version == 1
    assert ctx.audit.list_events() == []


def test_IfMatchDesatualizadoRetorna412ENadaMuda() -> None:
    ctx = _context()
    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=1)

    with pytest.raises(PreconditionFailedError):
        ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-hr"], expected_version=1)

    assert ctx.repository.get(PropertyType.HOTEL).sector_ids == ("sector-finance",)


def test_DuasAtualizacoesComAMesmaLeituraASegundaFalhaEAPrimeiraPermanece() -> None:
    ctx = _context()
    lida = ctx.service.get(ADMIN, PropertyType.HOTEL).version

    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=lida)
    with pytest.raises(PreconditionFailedError):
        ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-hr"], expected_version=lida)

    assert ctx.repository.get(PropertyType.HOTEL).sector_ids == ("sector-finance",)


def test_SetorInexistenteRetorna400ENenhumVinculoMuda() -> None:
    ctx = _context()
    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=1)

    with pytest.raises(UnknownSectorsError):
        ctx.service.replace(
            ADMIN, PropertyType.HOTEL, ["sector-hr", "sector-x"], expected_version=2
        )

    stored = ctx.repository.get(PropertyType.HOTEL)
    assert (stored.sector_ids, stored.version) == (("sector-finance",), 2)


def test_SetorInativoRetorna400ENenhumVinculoMuda() -> None:
    """TASK-ORG-015: o catalogo devolve o setor inativo, e o servico o recusa."""

    ctx = _context()

    with pytest.raises(UnknownSectorsError):
        ctx.service.replace(
            ADMIN, PropertyType.HOTEL, ["sector-finance", "sector-closed"], expected_version=1
        )

    assert ctx.repository.get(PropertyType.HOTEL).sector_ids == ()


def test_SetoresRepetidosSaoAceitosEOVinculoTemCadaSetorUmaVez() -> None:
    ctx = _context()

    view = ctx.service.replace(
        ADMIN,
        PropertyType.HOTEL,
        ["sector-finance", "sector-finance", "sector-hr", "sector-finance"],
        expected_version=1,
    )

    assert [s.sector_id for s in view.sectors] == ["sector-finance", "sector-hr"]


def test_RemoverOUltimoVinculoDeUmTipoTiraOTipoDaPresenca() -> None:
    ctx = _context()
    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=1)
    ctx.service.replace(ADMIN, PropertyType.HEADQUARTERS, ["sector-finance"], expected_version=1)
    assert set(ctx.repository.types_of_sector("sector-finance")) == {
        PropertyType.HOTEL,
        PropertyType.HEADQUARTERS,
    }

    ctx.service.replace(ADMIN, PropertyType.HOTEL, [], expected_version=2)

    assert ctx.repository.types_of_sector("sector-finance") == (PropertyType.HEADQUARTERS,)


def test_SetorSemVinculoAlgumTemPresencaVazia() -> None:
    assert _context().repository.types_of_sector("sector-hr") == ()


def test_RetiradaDeSetorComUsuariosRetorna409ComOsDetalhesENadaMuda() -> None:
    ctx = _context()
    ctx.service.replace(
        ADMIN, PropertyType.HEADQUARTERS, ["sector-reception", "sector-hr"], expected_version=1
    )
    ctx.inspector.blocked["sector-reception"] = BlockedSector(
        "sector-reception",
        "Recepção",
        (BlockingProperty("property-1", "Sede Curitiba", 12, 1),),
    )
    ctx.inspector.pending_invitations = 3

    with pytest.raises(PropertyTypeSectorRemovalBlockedError) as error:
        ctx.service.replace(ADMIN, PropertyType.HEADQUARTERS, ["sector-hr"], expected_version=2)

    assert error.value.details == {
        "sectors": [
            {
                "id": "sector-reception",
                "name": "Recepção",
                "properties": [
                    {
                        "id": "property-1",
                        "name": "Sede Curitiba",
                        "linkedUsersCount": 12,
                        "effects": {"pendingInvitationsCount": 1},
                    }
                ],
            }
        ],
        "effects": {"pendingInvitationsCount": 3},
    }
    stored = ctx.repository.get(PropertyType.HEADQUARTERS)
    assert (stored.sector_ids, stored.version) == (("sector-reception", "sector-hr"), 2)


def test_OInspetorSoVeOsSetoresRetirados() -> None:
    ctx = _context()
    ctx.service.replace(
        ADMIN, PropertyType.HOTEL, ["sector-finance", "sector-hr"], expected_version=1
    )

    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-hr", "sector-reception"], 2)

    assert ctx.inspector.calls == [(PropertyType.HOTEL, ("sector-finance",))]


def test_AdicionarSetorNaoConsultaOInspetor() -> None:
    ctx = _context()

    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=1)

    assert ctx.inspector.calls == []


def test_ConsultaSemPermissaoDeLeituraRetorna403() -> None:
    with pytest.raises(PermissionDeniedError) as error:
        _context().service.get(principal_with(PROPERTY_TYPES_SECTORS_UPDATE), PropertyType.HOTEL)

    assert error.value.required_permission == SECTORS_READ


def test_SubstituirSemPermissaoPropriaRetorna403MesmoComLeitura() -> None:
    ctx = _context()

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.replace(
            principal_with(SECTORS_READ), PropertyType.HOTEL, ["sector-finance"], expected_version=1
        )

    assert error.value.required_permission == PROPERTY_TYPES_SECTORS_UPDATE
    assert ctx.repository.get(PropertyType.HOTEL).version == 1


def test_PermissaoCondicionalAEscopoNaoAutorizaASubstituicao() -> None:
    scoped = Principal(
        user_id="user-1",
        permissions=(GrantedPermission(PROPERTY_TYPES_SECTORS_UPDATE, scope="sector"),),
    )

    with pytest.raises(PermissionDeniedError):
        _context().service.replace(scoped, PropertyType.HOTEL, [], expected_version=1)


def test_SubstituirGeraAuditoriaERecusaNao() -> None:
    ctx = _context()

    ctx.service.replace(
        ADMIN, PropertyType.HOTEL, ["sector-finance"], expected_version=1, correlation_id="corr-1"
    )
    with pytest.raises(PreconditionFailedError):
        ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-hr"], expected_version=1)

    [event] = ctx.audit.list_events()
    assert event.action is AuditAction.PROPERTY_TYPE_SECTORS_REPLACED
    assert event.resource_type == "property_type"
    assert event.resource_id == "hotel"
    assert event.correlation_id == "corr-1"


def test_CA7_SemAContagemDoServicoDeUsuariosARetiradaFalhaComDependenciaIndisponivel() -> None:
    ctx = _context()
    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-reception", "sector-hr"], 1)
    ctx.inspector.unavailable = True
    events = len(ctx.audit.list_events())

    with pytest.raises(DependencyUnavailableError):
        ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-hr"], 2)

    current = ctx.repository.get(PropertyType.HOTEL)
    assert (current.sector_ids, current.version) == (("sector-reception", "sector-hr"), 2)
    assert len(ctx.audit.list_events()) == events


def test_CA8_SoAcrescentarSetoresNaoConsultaOInspetor() -> None:
    ctx = _context()
    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-reception"], 1)
    ctx.inspector.unavailable = True

    view = ctx.service.replace(ADMIN, PropertyType.HOTEL, ["sector-reception", "sector-hr"], 2)

    assert [sector.sector_id for sector in view.sectors] == ["sector-reception", "sector-hr"]
    assert ctx.inspector.calls == []


# Historico (SPEC-012, T013; cenarios 1.4 e 1.9)


@dataclass
class HistoryTypeContext:
    """Setores s-a, s-b e s-c ativos, dois hoteis (um inativo) e uma sede."""

    service: PropertyTypeSectorService
    repository: InMemoryPropertyTypeSectorRepository
    sector_managers: InMemoryPropertySectorManagerRepository


def _property(property_id: str, property_type: PropertyType, active: bool = True) -> Property:
    prop = Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=property_data(type=property_type),
        created_at=FIXED_NOW,
        updated_at=FIXED_NOW,
    )

    return prop if active else prop.inactivate(updated_at=FIXED_NOW)


def _history_context() -> HistoryTypeContext:
    sectors = InMemorySectorRepository(
        [
            Sector.new(sector_id, name, SectorType.OPERATIONAL, FIXED_NOW, code=f"SET-{sector_id}")
            for sector_id, name in (("s-a", "Recepção"), ("s-b", "Cozinha"), ("s-c", "Lazer"))
        ]
    )
    sector_managers = InMemoryPropertySectorManagerRepository()
    repository = InMemoryPropertyTypeSectorRepository(
        sectors,
        properties=InMemoryPropertyRepository(
            [
                _property("hotel-1", PropertyType.HOTEL),
                _property("hotel-2", PropertyType.HOTEL, active=False),
                _property("sede", PropertyType.HEADQUARTERS),
            ]
        ),
        sector_managers=sector_managers,
    )
    service = PropertyTypeSectorService(
        repository=repository,
        sector_catalog=RepositorySectorCatalog(sectors),
        audit_trail=InMemoryAuditTrail(),
        cancellations=build_cancellations(),
        history_recorder=history_recorder(),
        clock=lambda: FIXED_NOW,
    )

    return HistoryTypeContext(service, repository, sector_managers)


def test_SetoresDoTipoGravamItemEmCadaPropriedadeEEmCadaSetorMudado() -> None:
    ctx = _history_context()
    ctx.repository.replace(PropertyType.HEADQUARTERS, ("s-c",), 1, NO_HISTORY)
    ctx.repository.replace(PropertyType.HOTEL, ("s-a", "s-b"), 1, NO_HISTORY)

    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["s-b", "s-c"], expected_version=2)

    entries = ctx.repository.history.entries
    sectors = {"sectors": (["s-a", "s-b"], ["s-b", "s-c"])}
    assert history_summary(entries) == [
        ("hotel-1", "linksChanged", "propertyTypeSectorsChanged", sectors),
        ("hotel-2", "linksChanged", "propertyTypeSectorsChanged", sectors),
        ("s-a", "linksChanged", None, {"propertyTypes": (["hotel"], [])}),
        ("s-c", "linksChanged", None, {"propertyTypes": (["headquarters"], ["hotel", "headquarters"])}),
    ]
    assert history_names(entries[0], "sectors") == (["Recepção", "Cozinha"], ["Cozinha", "Lazer"])


def test_SetorRetiradoDoTipoEncerraOsResponsaveisNoHistorico() -> None:
    ctx = _history_context()
    ctx.repository.replace(PropertyType.HOTEL, ("s-a", "s-b"), 1, NO_HISTORY)
    for sector_id, user_id in (("s-a", "u-1"), ("s-b", "u-2")):
        ctx.sector_managers.replace(
            "hotel-1", sector_id, (SectorManager(user_id, True, 0, FIXED_NOW, "x"),), 1, NO_HISTORY
        )

    ctx.service.replace(ADMIN, PropertyType.HOTEL, ["s-b"], expected_version=2)

    last = ctx.repository.history.entries[-1]
    assert history_summary([last]) == [
        ("hotel-1/s-a", "managersChanged", "sectorRemovedFromType", {"managers": (["u-1"], [])})
    ]
    assert history_names(last, "managers") == (["Nome u-1"], [])
    assert len(ctx.repository.history.entries) == 4


@pytest.mark.parametrize("sector_ids", [["s-a", "s-b"], ["s-b", "s-a"]], ids=["igual", "ordem"])
def test_MesmosSetoresDoTipoNaoGravamItem(sector_ids: list[str]) -> None:
    ctx = _history_context()
    ctx.repository.replace(PropertyType.HOTEL, ("s-a", "s-b"), 1, NO_HISTORY)

    ctx.service.replace(ADMIN, PropertyType.HOTEL, sector_ids, expected_version=2)

    assert ctx.repository.history.entries == ()
