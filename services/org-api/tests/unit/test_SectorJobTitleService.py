"""Casos de uso da lista de cargos do setor (TASK-ORG-010)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from history_support import history_names, history_recorder, history_summary

from org_api.application.errors import (
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorNotFoundError,
    UnknownJobTitlesError,
)
from org_api.application.history_recorder import NO_HISTORY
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
class Context:
    service: SectorJobTitleService
    repository: InMemorySectorJobTitleRepository
    audit: InMemoryAuditTrail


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
    service = SectorJobTitleService(
        repository=repository,
        sectors=sectors,
        job_titles=job_titles,
        audit_trail=audit,
        history_recorder=history_recorder(),
        audit_event_id_factory=lambda: "audit-1",
        clock=lambda: NOW,
    )

    return Context(service=service, repository=repository, audit=audit)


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
