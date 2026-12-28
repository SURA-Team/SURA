"""Casos de uso da lista de cargos do setor (TASK-ORG-010)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest
from history_support import history_names, history_recorder, history_summary
from invitation_cancellation_support import FakeInvitationCanceller, build_cancellations

from org_api.application.errors import (
    DependencyForbiddenError,
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorJobTitleRemovalBlockedError,
    SectorNotFoundError,
    UnknownJobTitlesError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.structure_link_counter import (
    StructureLinkCount,
    StructureLinkCountUnavailableError,
)
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.permissions import (
    SECTOR_JOB_TITLES_UPDATE,
    SECTORS_READ,
    GrantedPermission,
    Principal,
)
from org_api.domain.sector import Sector, SectorAlreadyInactiveError, SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)

NOW = datetime(2026, 10, 20, tzinfo=UTC)
ADMIN = Principal(
    user_id="admin-1",
    permissions=(GrantedPermission(SECTORS_READ), GrantedPermission(SECTOR_JOB_TITLES_UPDATE)),
)


@dataclass
class FakeLinkCounter:
    """`countStructureUserLinks` controlado pelos testes (SPEC-010)."""

    counts: dict[str, StructureLinkCount] = field(default_factory=dict)
    failure: Exception | None = None
    calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        raise AssertionError("A retirada de cargo conta por cargo dentro do setor.")

    def count_job_titles(self, job_title_ids, sector_id=None):  # type: ignore[no-untyped-def]
        self.calls.append((tuple(job_title_ids), sector_id))
        if self.failure is not None:
            raise self.failure
        return {item: self.counts.get(item, StructureLinkCount(0, 0)) for item in job_title_ids}


@dataclass
class Context:
    service: SectorJobTitleService
    repository: InMemorySectorJobTitleRepository
    audit: InMemoryAuditTrail
    counter: FakeLinkCounter


def _context() -> Context:
    """Setores s1 e s2 ativos e s3 inativo; cargos a e b ativos e x inativo."""

    sectors = InMemorySectorRepository()
    for sector_id in ("s1", "s2", "s3"):
        sectors.save(Sector.new(sector_id, sector_id, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"), NO_HISTORY)
    sectors.save(sectors.get_by_id("s3").inactivated(NOW), NO_HISTORY)

    job_titles = InMemoryJobTitleRepository()
    for number, job_title_id in enumerate(("a", "b", "x"), start=1):
        job_titles.save(
            JobTitle.new(job_title_id, f"CAR-{number:04d}", JobTitleData(name=job_title_id), NOW), NO_HISTORY
        )
    job_titles.save(job_titles.get_by_id("x").inactivate(NOW), NO_HISTORY)

    repository = InMemorySectorJobTitleRepository(sectors, job_titles)
    audit = InMemoryAuditTrail()
    counter = FakeLinkCounter()
    canceller = FakeInvitationCanceller()
    service = SectorJobTitleService(
        repository=repository,
        sectors=sectors,
        job_titles=job_titles,
        audit_trail=audit,
        link_counter=counter,
        cancellations=build_cancellations(audit, canceller),
        history_recorder=history_recorder(),
        audit_event_id_factory=lambda: "audit-1",
        clock=lambda: NOW,
    )

    return Context(service=service, repository=repository, audit=audit, counter=counter)


def _ids(view) -> list[str]:  # type: ignore[no-untyped-def]
    return [job_title.job_title_id for job_title in view.job_titles]


def test_SetorSemVinculoDevolveListaVaziaNaVersaoUm() -> None:
    view = _context().service.get(ADMIN, "s1")

    assert (view.job_titles, view.version) == ((), 1)


def test_SubstituirComCargosAtivosGravaETrazOsCargosCompletos() -> None:
    context = _context()

    view = context.service.replace(ADMIN, "s1", ["b", "a"], expected_version=1)

    assert _ids(view) == ["b", "a"]
    assert view.job_titles[0].code == "CAR-0002"
    assert view.version == 2
    assert _ids(context.service.get(ADMIN, "s1")) == ["b", "a"]


def test_CargosRepetidosSaoGravadosUmaVez() -> None:
    view = _context().service.replace(ADMIN, "s1", ["a", "a", "b"], expected_version=1)

    assert _ids(view) == ["a", "b"]


def test_MesmoCargoPodeConstarDaListaDeDoisSetores() -> None:
    context = _context()

    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)
    context.service.replace(ADMIN, "s2", ["a"], expected_version=1)

    assert context.repository.sectors_listing("a") == ("s1", "s2")


def test_VinculoASetorInativoERecusado() -> None:
    context = _context()

    with pytest.raises(SectorAlreadyInactiveError):
        context.service.replace(ADMIN, "s3", ["a"], expected_version=1)

    assert context.repository.get("s3").job_title_ids == ()
    assert context.audit.list_events() == []


@pytest.mark.parametrize("job_title_id", ["x", "nao-existe"])
def test_VinculoDeCargoInativoOuInexistenteERecusadoSemAplicarNada(job_title_id: str) -> None:
    context = _context()

    with pytest.raises(UnknownJobTitlesError):
        context.service.replace(ADMIN, "s1", ["a", job_title_id], expected_version=1)

    assert context.repository.get("s1").job_title_ids == ()


def test_AlteracaoDoVinculoGeraEventoDeAuditoria() -> None:
    context = _context()

    context.service.replace(ADMIN, "s1", ["a"], expected_version=1, correlation_id="corr-1")

    [event] = context.audit.list_events()
    assert event.action is AuditAction.SECTOR_JOB_TITLES_REPLACED
    assert (event.resource_type, event.resource_id) == ("sector", "s1")
    assert (event.user_id, event.correlation_id) == ("admin-1", "corr-1")


def test_SemIfMatchRetorna428EComVersaoDesatualizada412() -> None:
    context = _context()
    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)

    with pytest.raises(PreconditionRequiredError):
        context.service.replace(ADMIN, "s1", ["b"], expected_version=None)
    with pytest.raises(PreconditionFailedError):
        context.service.replace(ADMIN, "s1", ["b"], expected_version=1)

    assert context.repository.get("s1").job_title_ids == ("a",)


def test_SetorInexistenteRetorna404NaLeituraENaSubstituicao() -> None:
    context = _context()

    with pytest.raises(SectorNotFoundError):
        context.service.get(ADMIN, "nao-existe")
    with pytest.raises(SectorNotFoundError):
        context.service.replace(ADMIN, "nao-existe", [], expected_version=1)


def test_PermissoesExigidasNaLeituraENaSubstituicao() -> None:
    context = _context()
    reader = Principal(user_id="r", permissions=(GrantedPermission(SECTORS_READ),))
    scoped = Principal(
        user_id="s",
        permissions=(GrantedPermission(SECTOR_JOB_TITLES_UPDATE, scope="sector"),),
    )

    with pytest.raises(PermissionDeniedError) as denied:
        context.service.replace(reader, "s1", ["a"], expected_version=1)
    assert denied.value.required_permission == SECTOR_JOB_TITLES_UPDATE

    with pytest.raises(PermissionDeniedError):
        context.service.replace(scoped, "s1", ["a"], expected_version=1)

    with pytest.raises(PermissionDeniedError) as denied:
        context.service.get(Principal(user_id="n", permissions=()), "s1")
    assert denied.value.required_permission == SECTORS_READ


def _inactivate_job_title(context: Context, job_title_id: str) -> None:
    job_titles = context.service._job_titles
    job_titles.save(job_titles.get_by_id(job_title_id).inactivate(NOW), NO_HISTORY)


def test_CargoInativadoDepoisDeEntrarNaListaPodeContinuarNela() -> None:
    context = _context()
    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)
    _inactivate_job_title(context, "a")

    view = context.service.replace(ADMIN, "s1", ["a", "b"], expected_version=2)

    assert _ids(view) == ["a", "b"]
    assert view.job_titles[0].status.value == "inactive"


def test_CargoInativoRetiradoDaListaNaoPodeVoltar() -> None:
    context = _context()
    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)
    _inactivate_job_title(context, "a")
    context.service.replace(ADMIN, "s1", [], expected_version=2)

    with pytest.raises(UnknownJobTitlesError):
        context.service.replace(ADMIN, "s1", ["a"], expected_version=3)


def test_RetiradaDeCargoComOcupantesNoSetorERecusadaSemMudarNada() -> None:
    """SPEC-010, cenario 1.6 (`RN-ORG-203`): so o cargo com ocupantes aparece; o total de
    convites soma os dos dois cargos retirados."""

    context = _context()
    context.service.replace(ADMIN, "s1", ["a", "b"], expected_version=1)
    context.counter.counts = {"a": StructureLinkCount(4, 2), "b": StructureLinkCount(0, 3)}
    events = len(context.audit.list_events())

    with pytest.raises(SectorJobTitleRemovalBlockedError) as error:
        context.service.replace(ADMIN, "s1", [], expected_version=2)

    assert error.value.details == {
        "jobTitles": [
            {
                "id": "a",
                "name": "a",
                "linkedUsersCount": 4,
                "effects": {"pendingInvitationsCount": 2},
            }
        ],
        "effects": {"pendingInvitationsCount": 5},
    }
    stored = context.repository.get("s1")
    assert (stored.job_title_ids, stored.version) == (("a", "b"), 2)
    assert len(context.audit.list_events()) == events


def test_RetiradaDeCargoSoComConvitesEAplicadaEContaSoOsRetiradosNoSetor() -> None:
    """SPEC-010, cenarios 1.6 e 1.7."""

    context = _context()
    context.service.replace(ADMIN, "s1", ["a", "b"], expected_version=1)
    context.counter.counts = {"a": StructureLinkCount(0, 2), "b": StructureLinkCount(9, 0)}

    view = context.service.replace(ADMIN, "s1", ["b"], expected_version=2)

    assert _ids(view) == ["b"]
    assert context.counter.calls == [(("a",), "s1")]


def test_RetiradaSemServicoDeUsuariosEImpedidaEAcrescentarNaoDependeDele() -> None:
    """SPEC-010, cenario 1.9 (D10)."""

    context = _context()
    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)
    context.counter.failure = StructureLinkCountUnavailableError()

    with pytest.raises(DependencyUnavailableError):
        context.service.replace(ADMIN, "s1", ["b"], expected_version=2)
    assert context.repository.get("s1").job_title_ids == ("a",)

    context.counter.calls.clear()
    view = context.service.replace(ADMIN, "s1", ["b", "a"], expected_version=2)

    assert _ids(view) == ["b", "a"]
    assert context.counter.calls == []


def test_O403DoServicoDeUsuariosNaRetiradaERepassado() -> None:
    """SPEC-010, D14."""

    context = _context()
    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)
    context.counter.failure = StructureLinkCountUnavailableError()
    context.counter.failure.__cause__ = DependencyForbiddenError("users.links.read")

    with pytest.raises(PermissionDeniedError) as denied:
        context.service.replace(ADMIN, "s1", [], expected_version=2)

    assert denied.value.required_permission == "users.links.read"


# Historico (SPEC-012, T013; cenario 1.9)


def test_ListaDeCargosGravaItemNoSetorEEmCadaCargoMudado() -> None:
    context = _context()
    context.service.replace(ADMIN, "s2", ["b"], expected_version=1)
    context.service.replace(ADMIN, "s1", ["a"], expected_version=1)
    before = len(context.repository.history.entries)

    context.service.replace(ADMIN, "s1", ["b"], expected_version=2)

    entries = context.repository.history.entries[before:]
    assert history_summary(entries) == [
        ("s1", "linksChanged", None, {"jobTitles": (["a"], ["b"])}),
        ("a", "linksChanged", None, {"sectors": (["s1"], [])}),
        ("b", "linksChanged", None, {"sectors": (["s2"], ["s2", "s1"])}),
    ]
    assert history_names(entries[0], "jobTitles") == (["a"], ["b"])
    assert history_names(entries[2], "sectors") == (["s2"], ["s2", "s1"])
    assert {(entry.actor.id, entry.actor.name, entry.occurred_at) for entry in entries} == {
        ("admin-1", "Nome admin-1", NOW)
    }


def test_MesmosCargosNaoGravamItem() -> None:
    context = _context()
    context.service.replace(ADMIN, "s1", ["a", "b"], expected_version=1)
    before = context.repository.history.entries

    context.service.replace(ADMIN, "s1", ["b", "a"], expected_version=2)

    assert context.repository.history.entries == before
