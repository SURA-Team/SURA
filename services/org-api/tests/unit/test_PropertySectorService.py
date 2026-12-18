"""Caso de uso do setor dentro da propriedade (SPEC-009, T026 e T039).

Detalhe, consulta e troca da lista de responsaveis, com repositorios em memoria e dubles do
Servico de Usuarios. A ordem das recusas e a da pesquisa, D8.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest
from history_support import (
    HistoryNames,
    history_names,
    history_recorder,
    history_summary,
)
from property_fixtures import property_data

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyNotFoundError,
    SectorNotFoundError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.official_link import OfficialLink
from org_api.application.ports.sector_link_counter import (
    SectorLinkCount,
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.application.property_sector_service import PropertySectorService
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    PROPERTIES_READ,
    PROPERTY_SECTOR_MANAGERS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.property import (
    Property,
    PropertyAlreadyInactiveError,
    PropertyType,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import (
    SectorManager,
    SectorManagerRequest,
    SectorManagersInvalidError,
)
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)

NOW = datetime(2026, 12, 6, 15, 0, tzinfo=UTC)
BEFORE = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
P1, S1, S_OUTSIDE = "property-1", "sector-1", "sector-fora"
READER = Principal(user_id="leitor", permissions=(GrantedPermission(PROPERTIES_READ),))
EDITOR = Principal(
    user_id="admin", permissions=(GrantedPermission(PROPERTY_SECTOR_MANAGERS_UPDATE),)
)


@dataclass
class FakeCounter:
    counts: dict[tuple[str, str], SectorLinkCount] = field(default_factory=dict)
    available: bool = True

    def count(
        self, sector_ids: Sequence[str], property_ids: Sequence[str]
    ) -> Mapping[tuple[str, str], SectorLinkCount]:
        if not self.available:
            raise SectorLinkCountUnavailableError
        return {
            (s, p): self.counts.get((s, p), SectorLinkCount(0, 0))
            for s in sector_ids
            for p in property_ids
        }


@dataclass
class FakeLookup:
    """Colaboradores ativos do par (P1, S1): `u-1` a `u-5`; `u-inativo` esta inativo."""

    collaborators: set[str] = field(
        default_factory=lambda: {"u-1", "u-2", "u-3", "u-4", "u-5", "u-inativo"}
    )
    inactive: set[str] = field(default_factory=lambda: {"u-inativo"})
    available: bool = True
    calls: list[tuple[tuple[str, ...], str | None, str | None]] = field(default_factory=list)

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Mapping[str, UserLookupItem]:
        self.calls.append((tuple(user_ids), property_id, sector_id))
        if not self.available:
            raise UserLookupUnavailableError
        known = self.collaborators | {"dono", "u-fora"}
        return {
            user_id: UserLookupItem(
                id=user_id,
                name=f"Nome {user_id}",
                manager_candidate=False,
                status="inactive" if user_id in self.inactive else "active",
                sector_collaborator=(
                    user_id in self.collaborators if sector_id is not None else None
                ),
            )
            for user_id in user_ids
            if user_id in known
        }


@dataclass
class FakeLinks:
    links: dict[str, OfficialLink] = field(default_factory=dict)

    def official_link(self, user_id: str) -> OfficialLink | None:
        return self.links.get(user_id)


@dataclass
class Ctx:
    service: PropertySectorService
    properties: InMemoryPropertyRepository
    managers: InMemoryPropertySectorManagerRepository
    counter: FakeCounter
    lookup: FakeLookup
    audit: InMemoryAuditTrail
    history_names: HistoryNames


def _sector(sector_id: str) -> Sector:
    return Sector.new(sector_id, sector_id, SectorType.OPERATIONAL, BEFORE, code=f"SET-{sector_id}")


@pytest.fixture
def ctx() -> Ctx:
    properties = InMemoryPropertyRepository()
    properties.save(
        Property(
            property_id=P1,
            code="PRO-0001",
            data=property_data(
                managers=(PropertyManagerAssignment("dono", primary=True, started_at=BEFORE),)
            ),
            created_at=BEFORE,
            updated_at=BEFORE,
        ), NO_HISTORY
    )
    sectors = InMemorySectorRepository([_sector(S1), _sector(S_OUTSIDE)])
    type_sectors = InMemoryPropertyTypeSectorRepository(sectors)
    type_sectors.replace(PropertyType.HOTEL, (S1,), expected_version=1, history=NO_HISTORY)
    managers = InMemoryPropertySectorManagerRepository()
    counter, lookup, audit = FakeCounter(), FakeLookup(), InMemoryAuditTrail()
    names = HistoryNames()
    service = PropertySectorService(
        properties=properties,
        sectors=sectors,
        type_sectors=type_sectors,
        sector_managers=managers,
        sector_job_titles=InMemorySectorJobTitleRepository(sectors),
        job_titles=InMemoryJobTitleRepository(),
        audit_trail=audit,
        history_recorder=history_recorder(names),
        link_counter=counter,
        user_lookup=lookup,
        official_links=FakeLinks({"escopo": OfficialLink(P1, S1, "jt")}),
        audit_event_id_factory=lambda: "audit-1",
        clock=lambda: NOW,
    )
    return Ctx(service, properties, managers, counter, lookup, audit, names)


def _seed(ctx: Ctx, *roles: tuple[str, bool]) -> None:
    current = ctx.managers.get(P1, S1)
    ctx.managers.replace(
        P1,
        S1,
        tuple(SectorManager(u, p, i, BEFORE, "antigo") for i, (u, p) in enumerate(roles)),
        current.version, NO_HISTORY,
    )


def _request(*roles: tuple[str, bool]) -> tuple[SectorManagerRequest, ...]:
    return tuple(SectorManagerRequest(u, p) for u, p in roles)


def _replace(ctx: Ctx, version: int | None, *roles: tuple[str, bool]):  # type: ignore[no-untyped-def]
    target = ctx.service.target_for_replace(EDITOR, P1, S1, version)
    return ctx.service.replace(EDITOR, target, _request(*roles), correlation_id="corr-1")


def _inactivate(ctx: Ctx) -> None:
    prop = ctx.properties.get_by_id(P1)
    assert prop is not None
    ctx.properties.save(prop.inactivate(updated_at=NOW), NO_HISTORY)


# Detalhe


def test_DetalheTrazContagemSituacaoNomesEReferenciaDoSetor(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True), ("u-2", False))
    ctx.counter.counts[(S1, P1)] = SectorLinkCount(7, 1)

    view = ctx.service.get_detail(READER, P1, S1)

    assert (view.collaborators_count, view.link_status) == (7, "withCollaborators")
    assert (view.managers.reference.source, view.managers.reference.manager_id) == ("sector", "u-1")
    assert view.managers.names == {"u-1": "Nome u-1", "u-2": "Nome u-2"}
    assert view.managers.version == 2
    # Nomes sem o setor: a leitura nao confere ninguem.
    assert ctx.lookup.calls == [(("u-1", "u-2"), None, None)]


def test_DetalheSemUsersApiDegradaSemFalhar(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True))
    ctx.counter.available = False
    ctx.lookup.available = False

    view = ctx.service.get_detail(READER, P1, S1)

    assert (view.collaborators_count, view.link_status) == (None, None)
    assert view.managers.names == {}


def test_DetalheDeListaVaziaReferenciaOPrincipalDaPropriedade(ctx: Ctx) -> None:
    view = ctx.service.get_detail(READER, P1, S1)

    assert view.managers.managers == ()
    assert (view.managers.reference.source, view.managers.reference.manager_id) == (
        "property",
        "dono",
    )
    assert view.managers.names == {"dono": "Nome dono"}


@pytest.mark.parametrize(
    ("property_id", "sector_id", "error"),
    [
        ("property-x", S1, PropertyNotFoundError),
        (P1, "sector-x", SectorNotFoundError),
        (P1, S_OUTSIDE, SectorNotFoundError),
    ],
    ids=["propriedade", "setor", "setor-fora-do-tipo"],
)
def test_DetalheInexistenteE404(ctx: Ctx, property_id: str, sector_id: str, error: type) -> None:
    with pytest.raises(error):
        ctx.service.get_detail(READER, property_id, sector_id)


def test_ComEscopoOutraPropriedadeE403AntesDoBanco(ctx: Ctx) -> None:
    scoped = Principal(user_id="escopo", permissions=(GrantedPermission(PROPERTIES_READ, "property"),))

    with pytest.raises(PermissionDeniedError):
        ctx.service.get_detail(scoped, "property-x", S1)

    assert ctx.service.get_detail(scoped, P1, S1).property.property_id == P1


# Troca


def test_TrocaGravaSobeAVersaoEAuditaSoIdentificadores(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True))

    view = _replace(ctx, 2, ("u-1", False), ("u-2", True))

    assert view.version == 3
    assert [(m.user_id, m.primary) for m in view.managers] == [("u-2", True), ("u-1", False)]
    stored = {m.user_id: m for m in ctx.managers.get(P1, S1).managers}
    assert (stored["u-1"].assigned_at, stored["u-1"].assigned_by) == (BEFORE, "antigo")
    assert (stored["u-2"].assigned_at, stored["u-2"].assigned_by) == (NOW, "admin")
    # Uma so chamada, com o setor e todos da lista; so quem entra e conferido (DEC-058, q2).
    assert len(ctx.lookup.calls) == 1
    user_ids, property_id, sector_id = ctx.lookup.calls[0]
    assert (set(user_ids), property_id, sector_id) == ({"u-1", "u-2"}, P1, S1)
    assert user_ids[0] == "u-2"
    [event] = ctx.audit.list_events()
    assert event.action is AuditAction.PROPERTY_SECTOR_MANAGERS_REPLACED
    assert event.correlation_id == "corr-1"
    assert event.metadata["addedUserIds"] == ["u-2"]
    assert event.metadata["previousPrimaryUserId"] == "u-1"
    assert event.metadata["newPrimaryUserId"] == "u-2"


def test_TrocaSemIfMatchE428(ctx: Ctx) -> None:
    with pytest.raises(PreconditionRequiredError):
        ctx.service.target_for_replace(EDITOR, P1, S1, None)


def test_TrocaSemAPermissaoE403(ctx: Ctx) -> None:
    with pytest.raises(PermissionDeniedError):
        ctx.service.target_for_replace(READER, P1, S1, 1)


def test_RegrasDaListaVemAntesDaPropriedadeInativaEDaVersao(ctx: Ctx) -> None:
    _inactivate(ctx)

    with pytest.raises(SectorManagersInvalidError):
        _replace(ctx, 9, ("u-1", False), ("u-2", False))


def test_PropriedadeInativaVemAntesDaVersao(ctx: Ctx) -> None:
    _inactivate(ctx)

    with pytest.raises(PropertyAlreadyInactiveError):
        _replace(ctx, 9, ("u-1", True))


def test_VersaoVemAntesDaConferencia(ctx: Ctx) -> None:
    with pytest.raises(PreconditionFailedError):
        _replace(ctx, 9, ("u-fora", True))

    assert ctx.lookup.calls == []


@pytest.mark.parametrize("who", ["u-fora", "u-inativo", "u-desconhecido"])
def test_QuemNaoEColaboradorAtivoDoParERecusadoNoItem(ctx: Ctx, who: str) -> None:
    with pytest.raises(SectorManagersInvalidError) as error:
        _replace(ctx, 1, ("u-1", True), (who, False))

    assert error.value.field == "managers[1].userId"
    assert ctx.managers.get(P1, S1).version == 1


def test_UsersApiForaNaConferenciaE503(ctx: Ctx) -> None:
    ctx.lookup.available = False

    with pytest.raises(DependencyUnavailableError):
        _replace(ctx, 1, ("u-1", True))

    assert ctx.managers.get(P1, S1).version == 1


def test_TrocaSemMudancaNaoGravaNemAudita(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True), ("u-2", False))

    view = _replace(ctx, 2, ("u-2", False), ("u-1", True))

    assert view.version == 2
    assert ctx.audit.list_events() == []
    # Sem ninguem entrando, a mesma chamada unica traz so os nomes (DEC-058, q2).
    assert [(set(ids), p, s) for ids, p, s in ctx.lookup.calls] == [({"u-1", "u-2"}, P1, S1)]


def test_TrocaSemQuemEntraPassaComOUsersApiFora(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True), ("u-2", False))
    ctx.lookup.available = False

    view = _replace(ctx, 2, ("u-1", True))

    assert view.version == 3
    assert view.names == {}


# Historico (SPEC-012, T012; cenario 1.4)


def test_TrocaGravaManagersChangedNoSetorNaPropriedade(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True), ("u-2", False))

    _replace(ctx, 2, ("u-3", True), ("u-1", False))

    (entry,) = ctx.managers.history.entries
    assert history_summary([entry]) == [
        (f"{P1}/{S1}", "managersChanged", None, {"managers": (["u-1", "u-2"], ["u-3", "u-1"])})
    ]
    assert history_names(entry, "managers") == (
        ["Nome u-1", "Nome u-2"],
        ["Nome u-3", "Nome u-1"],
    )
    assert (entry.actor.id, entry.actor.name, entry.occurred_at) == ("admin", "Nome admin", NOW)
    # Quem ficou ou entrou ja veio com nome na conferencia (research D3).
    assert ctx.history_names.calls == [("admin", "u-2")]


def test_TrocaPelaMesmaListaNaoGravaItem(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True), ("u-2", False))

    _replace(ctx, 2, ("u-1", True), ("u-2", False))

    assert ctx.managers.history.entries == ()


def test_TrocaRecusadaNaoGravaItem(ctx: Ctx) -> None:
    _seed(ctx, ("u-1", True))

    with pytest.raises(PreconditionFailedError):
        _replace(ctx, 1, ("u-2", True))

    assert ctx.managers.history.entries == ()
