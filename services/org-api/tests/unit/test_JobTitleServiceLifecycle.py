"""Testes de ativacao, inativacao e exclusao de cargo (TASK-ORG-004, ADR-020)."""

from __future__ import annotations

import pytest
from job_title_fixtures import (
    ADMIN,
    build_job_title_context,
    make_job_title,
    principal_with,
)

from org_api.application.errors import (
    DependencyForbiddenError,
    DependencyUnavailableError,
    JobTitleHasLinkedUsersError,
    JobTitleInUseError,
    JobTitleNotFoundError,
    PermissionDeniedError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.structure_link_counter import (
    StructureLinkCountUnavailableError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import (
    JobTitleAlreadyActiveError,
    JobTitleAlreadyInactiveError,
    JobTitleStatus,
)
from org_api.domain.permissions import (
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
)


class FakeUsageInspector:
    """Informa o uso definido pelo teste e guarda os cargos consultados."""

    def __init__(self, usage: JobTitleUsage) -> None:
        self.usage = usage
        self.inspected: list[str] = []

    def inspect(self, job_title_id: str) -> JobTitleUsage:
        self.inspected.append(job_title_id)
        return self.usage


def _context(usage: JobTitleUsage | None = None, **job_titles):
    inspector = FakeUsageInspector(usage or JobTitleUsage())
    ctx = build_job_title_context(usage_inspector=inspector)
    ctx.repository.save(make_job_title(1, name="Ativo"), NO_HISTORY)
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)
    return ctx, inspector


def test_InativarMudaASituacaoEGravaOCargo() -> None:
    ctx, _ = _context()

    inactive = ctx.service.inactivate(ADMIN, "job-title-1").job_title

    assert inactive.status is JobTitleStatus.INACTIVE
    assert ctx.repository.get_by_id("job-title-1") == inactive


def test_InativarCargoJaInativoRetornaConflitoSemConsultarOUso() -> None:
    ctx, inspector = _context()

    with pytest.raises(JobTitleAlreadyInactiveError):
        ctx.service.inactivate(ADMIN, "job-title-2")

    assert inspector.inspected == []


def test_InativarComOcupantesAtivosEBloqueado() -> None:
    ctx, _ = _context(JobTitleUsage(linked_users_count=15, pending_invitations_count=1))

    with pytest.raises(JobTitleHasLinkedUsersError) as error:
        ctx.service.inactivate(ADMIN, "job-title-1")

    assert error.value.details == {
        "linkedUsersCount": 15,
        "effects": {"pendingInvitationsCount": 1, "subordinatesCount": 0},
    }
    assert ctx.repository.get_by_id("job-title-1").is_active


def test_InativarComConvitePendenteNaoEBloqueado() -> None:
    # ADR-052: o convite nao bloqueia.
    ctx, _ = _context(JobTitleUsage(pending_invitations_count=1))

    assert ctx.service.inactivate(ADMIN, "job-title-1").job_title.status is JobTitleStatus.INACTIVE


@pytest.mark.parametrize("operation", ["inactivate", "delete"])
def test_SemServicoDeUsuariosAOperacaoEImpedida(
    operation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx, inspector = _context()

    def falhar(job_title_id: str) -> JobTitleUsage:
        del job_title_id
        raise StructureLinkCountUnavailableError

    monkeypatch.setattr(inspector, "inspect", falhar)

    with pytest.raises(DependencyUnavailableError):
        getattr(ctx.service, operation)(ADMIN, "job-title-1")

    assert ctx.repository.get_by_id("job-title-1").is_active


@pytest.mark.parametrize("operation", ["inactivate", "delete"])
def test_O403DoServicoDeUsuariosERepassado(
    operation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx, inspector = _context()

    def recusar(job_title_id: str) -> JobTitleUsage:
        del job_title_id
        raise StructureLinkCountUnavailableError from DependencyForbiddenError("users.links.read")

    monkeypatch.setattr(inspector, "inspect", recusar)

    with pytest.raises(PermissionDeniedError) as error:
        getattr(ctx.service, operation)(ADMIN, "job-title-1")

    assert error.value.required_permission == "users.links.read"


def test_InativarCargoListadoPorSetorNaoEBloqueado() -> None:
    ctx, _ = _context(JobTitleUsage(sectors_count=3))

    assert ctx.service.inactivate(ADMIN, "job-title-1").job_title.status is JobTitleStatus.INACTIVE


def test_AtivarReativaOCargoInativo() -> None:
    ctx, _ = _context()

    activated = ctx.service.activate(ADMIN, "job-title-2")

    assert activated.status is JobTitleStatus.ACTIVE
    assert ctx.repository.get_by_id("job-title-2") == activated


def test_AtivarCargoJaAtivoRetornaConflito() -> None:
    ctx, _ = _context()

    with pytest.raises(JobTitleAlreadyActiveError):
        ctx.service.activate(ADMIN, "job-title-1")


def test_AtivarEInativarSemPermissaoDeAtualizacaoRetorna403() -> None:
    ctx, _ = _context()
    reader = principal_with(JOB_TITLES_READ)

    for operation in (ctx.service.activate, ctx.service.inactivate):
        with pytest.raises(PermissionDeniedError) as error:
            operation(reader, "job-title-1")
        assert error.value.required_permission == JOB_TITLES_UPDATE


def test_AtivarEInativarCargoInexistenteRetorna404() -> None:
    ctx, _ = _context()

    for operation in (ctx.service.activate, ctx.service.inactivate, ctx.service.delete):
        with pytest.raises(JobTitleNotFoundError):
            operation(ADMIN, "inexistente")


def test_ExcluirRemoveOCargoQueNuncaEntrouEmUso() -> None:
    ctx, _ = _context()

    ctx.service.delete(ADMIN, "job-title-1")

    assert ctx.repository.get_by_id("job-title-1") is None


def test_ExcluirCargoListadoPorSetorRetornaEmUsoEMantemOCargo() -> None:
    ctx, _ = _context(JobTitleUsage(sectors_count=2, linked_users_count=15))

    with pytest.raises(JobTitleInUseError) as error:
        ctx.service.delete(ADMIN, "job-title-1")

    assert error.value.details == {"sectorsCount": 2, "linkedUsersCount": 15}
    assert ctx.repository.get_by_id("job-title-1") is not None


def test_ExcluirCargoComOcupantesRetornaEmUso() -> None:
    ctx, _ = _context(JobTitleUsage(linked_users_count=1))

    with pytest.raises(JobTitleInUseError):
        ctx.service.delete(ADMIN, "job-title-1")


def test_ExcluirSemPermissaoDeExclusaoRetorna403MesmoComPermissaoDeAtualizacao() -> None:
    ctx, _ = _context()

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.delete(principal_with(JOB_TITLES_UPDATE), "job-title-1")

    assert error.value.required_permission == JOB_TITLES_DELETE
    assert ctx.repository.get_by_id("job-title-1") is not None


def test_ExcluirLiberaONomeParaUmNovoCargo() -> None:
    from org_api.domain.job_title import JobTitleData

    ctx, _ = _context()
    ctx.service.delete(ADMIN, "job-title-1")

    created = ctx.service.create(ADMIN, JobTitleData(name="ativo"))

    assert created.name == "ativo"


def test_OperacoesGeramEventosDeAuditoria() -> None:
    ctx, _ = _context()

    ctx.service.inactivate(ADMIN, "job-title-1", correlation_id="corr-1")
    ctx.service.activate(ADMIN, "job-title-1")
    ctx.service.delete(ADMIN, "job-title-1")

    events = ctx.audit.list_events()
    assert [event.action for event in events] == [
        AuditAction.JOB_TITLE_INACTIVATED,
        AuditAction.JOB_TITLE_ACTIVATED,
        AuditAction.JOB_TITLE_DELETED,
    ]
    assert events[0].correlation_id == "corr-1"
    assert {event.resource_id for event in events} == {"job-title-1"}


def test_OperacaoRecusadaNaoGeraAuditoria() -> None:
    ctx, _ = _context(JobTitleUsage(linked_users_count=1))

    with pytest.raises(JobTitleHasLinkedUsersError):
        ctx.service.inactivate(ADMIN, "job-title-1")
    with pytest.raises(JobTitleInUseError):
        ctx.service.delete(ADMIN, "job-title-1")

    assert ctx.audit.list_events() == []
