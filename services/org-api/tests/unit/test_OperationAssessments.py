"""Avaliacoes `assess_*` das seis operacoes (SPEC-010, T027; D6 e data-model.md).

A recusa e a consulta previa usam a mesma avaliacao. Os cenarios 1.1 a 1.6, 1.8 e 1.9 sao
conferidos aqui sem HTTP: o que impede, os efeitos e a falta do Servico de Usuarios.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pytest
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from job_title_fixtures import BASE_TIME, build_job_title_context, make_job_title
from property_fixtures import build_context
from sector_fixtures import build_sector_context

from org_api.application.errors import (
    DependencyForbiddenError,
    DependencyUnavailableError,
    PermissionDeniedError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    BlockingProperty,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import (
    StructureLinkCount,
    StructureLinkCountUnavailableError,
)
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.domain.operation_impact import OperationImpact
from org_api.domain.property import PropertyType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)


@dataclass
class Links:
    """Servico de Usuarios simulado nos ports das cinco fontes; `failure` o tira do ar."""

    result: Any = None
    failure: Exception | None = None
    calls: list[tuple[Any, ...]] = field(default_factory=list)

    def _answer(self, *args: Any) -> Any:
        self.calls.append(args)
        if self.failure is not None:
            raise self.failure
        return self.result

    def find_blocking_links(self, sector_id: str) -> Any:
        return self._answer(sector_id)

    def inspect(self, job_title_id: str) -> Any:
        return self._answer(job_title_id)

    def inspect_removal(self, property_type: PropertyType, sector_ids: Any) -> Any:
        return self._answer(property_type, tuple(sector_ids))

    def count_job_titles(self, job_title_ids: Any, sector_id: str | None = None) -> Any:
        return self._answer(tuple(job_title_ids), sector_id)

    def count_property_links(self, property_ids: Any) -> Any:
        return self._answer(tuple(property_ids))


def _assess_property(linked: int, invitations: int) -> OperationImpact:
    ctx = build_context()
    ctx.counter.counts["p-1"] = linked
    ctx.counter.pending_invitations["p-1"] = invitations

    return ctx.service.assess_inactivation("p-1")


def _assess_sector(links: Links) -> OperationImpact:
    ctx = build_sector_context()
    ctx.service._link_inspector = links  # type: ignore[assignment]

    return ctx.service.assess_inactivation("s-1")


def _job_title_service(links: Links):  # type: ignore[no-untyped-def]
    """Cargo 1 com os cargos 2 (ativo) e 3 (inativo) logo abaixo e o 4 abaixo do 2."""

    ctx = build_job_title_context(usage_inspector=links)  # type: ignore[arg-type]
    for number in range(1, 5):
        ctx.repository.save(make_job_title(number), NO_HISTORY)
    for child, parent in ((2, 1), (3, 1), (4, 2)):
        ctx.repository.update_parent(f"job-title-{child}", f"job-title-{parent}", BASE_TIME, NO_HISTORY)
    ctx.repository.save(ctx.repository.get_by_id("job-title-3").inactivate(BASE_TIME), NO_HISTORY)

    return ctx.service


def _assess_type_removal(links: Links) -> OperationImpact:
    service = PropertyTypeSectorService(
        repository=InMemoryPropertyTypeSectorRepository(),
        sector_catalog=InMemorySectorCatalog([]),
        audit_trail=InMemoryAuditTrail(),
        cancellations=build_cancellations(),
        history_recorder=history_recorder(),
        inspector=links,
    )

    return service.assess_removal(PropertyType.HOTEL, ["s-1", "s-2"])


def _assess_list_removal(links: Links) -> OperationImpact:
    service = SectorJobTitleService(
        repository=InMemorySectorJobTitleRepository(),
        sectors=InMemorySectorRepository(),
        job_titles=InMemoryJobTitleRepository([make_job_title(1), make_job_title(2)]),
        audit_trail=InMemoryAuditTrail(),
        cancellations=build_cancellations(),
        history_recorder=history_recorder(),
        link_counter=links,  # type: ignore[arg-type]
    )

    return service.assess_removal("s-1", ["job-title-1", "job-title-2"])


@pytest.mark.parametrize(("linked", "code"), [(4, "PROPERTY_HAS_LINKED_USERS"), (0, None)])
def test_Cenario11_PropriedadeSoEImpedidaPorColaboradores(linked: int, code: str | None) -> None:
    assert _assess_property(linked, 2) == OperationImpact(
        blocked=code is not None,
        code=code,
        details={"linkedUsersCount": linked, "effects": {"pendingInvitationsCount": 2}},
    )


@pytest.mark.parametrize(
    ("types", "code"), [(("hotel",), "SECTOR_HAS_LINKED_USERS"), ((), None)]
)
def test_Cenario12_SetorSoEImpedidoPorTipoDePropriedade(
    types: tuple[str, ...], code: str | None
) -> None:
    links = Links(
        SectorBlockingLinks(
            property_types=types,
            linked_users_count=7,
            pending_invitations_count=3,
            job_titles_count=5,
        )
    )

    assert _assess_sector(links) == OperationImpact(
        blocked=code is not None,
        code=code,
        details={
            "propertyTypes": list(types),
            "effects": {"pendingInvitationsCount": 3, "removedJobTitlesCount": 5},
        },
    )


@pytest.mark.parametrize(("linked", "code"), [(15, "JOB_TITLE_HAS_LINKED_USERS"), (0, None)])
def test_Cenario13_CargoSoEImpedidoPorOcupantes(linked: int, code: str | None) -> None:
    # A lista de setores, os convites e os dois cargos logo abaixo nao impedem.
    links = Links(
        JobTitleUsage(sectors_count=2, linked_users_count=linked, pending_invitations_count=1)
    )

    assert _job_title_service(links).assess_inactivation("job-title-1") == OperationImpact(
        blocked=code is not None,
        code=code,
        details={
            "linkedUsersCount": linked,
            "effects": {"pendingInvitationsCount": 1, "subordinatesCount": 2},
        },
    )


@pytest.mark.parametrize(
    ("sectors", "linked", "code"),
    [(2, 0, "JOB_TITLE_IN_USE"), (0, 4, "JOB_TITLE_IN_USE"), (0, 0, None)],
)
def test_Cenario14_ExclusaoEImpedidaPelaListaOuPorOcupantes(
    sectors: int, linked: int, code: str | None
) -> None:
    links = Links(
        JobTitleUsage(
            sectors_count=sectors, linked_users_count=linked, pending_invitations_count=1
        )
    )

    # Sem `effects`: a exclusao nao cancela convites (D9).
    assert _job_title_service(links).assess_deletion("job-title-1") == OperationImpact(
        blocked=code is not None,
        code=code,
        details={"sectorsCount": sectors, "linkedUsersCount": linked},
    )


def test_Cenario15_RetiradaDeSetorTrazAsPropriedadesEOTotalDeConvites() -> None:
    links = Links(
        SectorRemovalLinks(
            blocked=(
                BlockedSector("s-1", "Recepção", (BlockingProperty("p-1", "Hotel", 12, 0),)),
            ),
            pending_invitations_count=3,
        )
    )

    assert _assess_type_removal(links) == OperationImpact(
        blocked=True,
        code="SECTOR_HAS_LINKED_USERS",
        details={
            "sectors": [
                {
                    "id": "s-1",
                    "name": "Recepção",
                    "properties": [
                        {
                            "id": "p-1",
                            "name": "Hotel",
                            "linkedUsersCount": 12,
                            "effects": {"pendingInvitationsCount": 0},
                        }
                    ],
                }
            ],
            "effects": {"pendingInvitationsCount": 3},
        },
    )
    assert links.calls == [(PropertyType.HOTEL, ("s-1", "s-2"))]


def test_Cenario15_RetiradaDeSetorSoComConvitesNaoEImpedida() -> None:
    impact = _assess_type_removal(Links(SectorRemovalLinks(pending_invitations_count=3)))

    assert impact == OperationImpact(
        blocked=False,
        code=None,
        details={"sectors": [], "effects": {"pendingInvitationsCount": 3}},
    )


def test_Cenario16_RetiradaDeCargoTrazSoOsComOcupantesEOTotalDeConvites() -> None:
    links = Links(
        {"job-title-1": StructureLinkCount(4, 2), "job-title-2": StructureLinkCount(0, 3)}
    )

    assert _assess_list_removal(links) == OperationImpact(
        blocked=True,
        code="JOB_TITLE_HAS_LINKED_USERS",
        details={
            "jobTitles": [
                {
                    "id": "job-title-1",
                    "name": "Cargo 1",
                    "linkedUsersCount": 4,
                    "effects": {"pendingInvitationsCount": 2},
                }
            ],
            "effects": {"pendingInvitationsCount": 5},
        },
    )
    assert links.calls == [(("job-title-1", "job-title-2"), "s-1")]


def test_Cenario16_RetiradaDeCargoSoComConvitesNaoEImpedida() -> None:
    links = Links(
        {"job-title-1": StructureLinkCount(0, 0), "job-title-2": StructureLinkCount(0, 3)}
    )

    assert _assess_list_removal(links) == OperationImpact(
        blocked=False,
        code=None,
        details={"jobTitles": [], "effects": {"pendingInvitationsCount": 3}},
    )


def _property_with(links: Links) -> OperationImpact:
    ctx = build_context()
    ctx.service._collaborator_counter = links  # type: ignore[assignment]

    return ctx.service.assess_inactivation("p-1")


ASSESSMENTS: dict[str, tuple[Callable[[Links], Any], type[Exception]]] = {
    "inactivateProperty": (_property_with, CollaboratorCountUnavailableError),
    "inactivateSector": (_assess_sector, StructureLinkCountUnavailableError),
    "inactivateJobTitle": (
        lambda links: _job_title_service(links).assess_inactivation("job-title-1"),
        StructureLinkCountUnavailableError,
    ),
    "deleteJobTitle": (
        lambda links: _job_title_service(links).assess_deletion("job-title-1"),
        StructureLinkCountUnavailableError,
    ),
    "replacePropertyTypeSectors": (_assess_type_removal, SectorLinkCountUnavailableError),
    "replaceSectorJobTitles": (_assess_list_removal, StructureLinkCountUnavailableError),
}


@pytest.mark.parametrize("name", ASSESSMENTS)
def test_Cenario19_SemServicoDeUsuariosAAvaliacaoFalha(name: str) -> None:
    assess, unavailable = ASSESSMENTS[name]

    with pytest.raises(DependencyUnavailableError):
        assess(Links(failure=unavailable()))


@pytest.mark.parametrize("name", ASSESSMENTS)
def test_O403DoServicoDeUsuariosERepassadoNaAvaliacao(name: str) -> None:
    """D14: `users.links.read` so com escopo continua 403, e nao 503."""

    assess, unavailable = ASSESSMENTS[name]
    failure = unavailable()
    failure.__cause__ = DependencyForbiddenError("users.links.read")

    with pytest.raises(PermissionDeniedError) as denied:
        assess(Links(failure=failure))

    assert denied.value.required_permission == "users.links.read"
