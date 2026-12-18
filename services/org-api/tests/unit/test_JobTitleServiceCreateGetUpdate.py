"""Testes de cadastro, consulta e edicao de cargo (TASK-ORG-004, ADR-020)."""

from __future__ import annotations

import pytest
from job_title_fixtures import (
    ADMIN,
    build_job_title_context,
    make_job_title,
    principal_with,
)

from org_api.application.errors import (
    JobTitleAlreadyExistsError,
    JobTitleNotFoundError,
    PermissionDeniedError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import JobTitleData, JobTitleStatus
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
)


def test_CadastroCriaCargoAtivoComCodigoGerado() -> None:
    ctx = build_job_title_context()

    job_title = ctx.service.create(
        ADMIN, JobTitleData(name="Recepcionista", description="Atende na recepção.")
    )

    assert job_title.status is JobTitleStatus.ACTIVE
    assert job_title.code == "CAR-0001"
    assert job_title.name == "Recepcionista"
    assert job_title.data.description == "Atende na recepção."
    assert ctx.repository.get_by_id(job_title.job_title_id) == job_title


def test_CodigosSaoSequenciaisEPermanentes() -> None:
    ctx = build_job_title_context()

    first = ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))
    second = ctx.service.create(ADMIN, JobTitleData(name="Camareira"))

    assert (first.code, second.code) == ("CAR-0001", "CAR-0002")


def test_DescricaoEOpcional() -> None:
    ctx = build_job_title_context()

    job_title = ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))

    assert job_title.data.description is None


def test_NomeRepetidoComOutraCaixaOuAcentoRetorna409EmQualquerSetor() -> None:
    ctx = build_job_title_context()
    ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))

    with pytest.raises(JobTitleAlreadyExistsError):
        ctx.service.create(ADMIN, JobTitleData(name="  RECEPCIONÍSTA "))


def test_NomeRepetidoNaoGastaNumeroDaSequencia() -> None:
    ctx = build_job_title_context()
    ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))

    with pytest.raises(JobTitleAlreadyExistsError):
        ctx.service.create(ADMIN, JobTitleData(name="recepcionista"))
    next_job_title = ctx.service.create(ADMIN, JobTitleData(name="Camareira"))

    assert next_job_title.code == "CAR-0002"


def test_CadastroSemPermissaoNaoGravaNemAudita() -> None:
    ctx = build_job_title_context()

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.create(principal_with(JOB_TITLES_READ), JobTitleData(name="Recepcionista"))

    assert error.value.required_permission == JOB_TITLES_CREATE
    assert ctx.audit.list_events() == []
    assert ctx.sequence.next_value() == 1


def test_CadastroGeraEventoDeAuditoriaComUsuarioECorrelacao() -> None:
    ctx = build_job_title_context()

    job_title = ctx.service.create(
        principal_with(JOB_TITLES_CREATE, user_id="user-7"),
        JobTitleData(name="Recepcionista"),
        correlation_id="corr-1",
    )

    [event] = ctx.audit.list_events()
    assert event.action is AuditAction.JOB_TITLE_CREATED
    assert event.resource_type == "job_title"
    assert event.resource_id == job_title.job_title_id
    assert event.user_id == "user-7"
    assert event.correlation_id == "corr-1"


def test_ConsultaDevolveCargoAtivoOuInativo() -> None:
    ctx = build_job_title_context()
    ctx.repository.save(make_job_title(1, name="Ativo"), NO_HISTORY)
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)

    assert ctx.service.get(ADMIN, "job-title-1").name == "Ativo"
    assert ctx.service.get(ADMIN, "job-title-2").status is JobTitleStatus.INACTIVE


def test_ConsultaDeCargoInexistenteRetorna404() -> None:
    with pytest.raises(JobTitleNotFoundError):
        build_job_title_context().service.get(ADMIN, "inexistente")


def test_ConsultaSemPermissaoDeLeituraRetorna403() -> None:
    ctx = build_job_title_context()
    ctx.repository.save(make_job_title(1), NO_HISTORY)

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.get(principal_with(JOB_TITLES_CREATE), "job-title-1")

    assert error.value.required_permission == JOB_TITLES_READ


def test_EdicaoTrocaNomeEDescricaoEPreservaCodigoESituacao() -> None:
    ctx = build_job_title_context()
    created = ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))

    edited = ctx.service.update(
        ADMIN,
        created.job_title_id,
        JobTitleData(name="Recepcionista Sênior", description="Lidera a recepção."),
    )

    assert edited.name == "Recepcionista Sênior"
    assert edited.data.description == "Lidera a recepção."
    assert edited.code == created.code
    assert edited.status is created.status
    assert ctx.repository.get_by_id(created.job_title_id) == edited


def test_EdicaoPodeManterOMesmoNome() -> None:
    ctx = build_job_title_context()
    created = ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))

    edited = ctx.service.update(
        ADMIN, created.job_title_id, JobTitleData(name="RECEPCIONISTA", description="Nova.")
    )

    assert edited.data.description == "Nova."


def test_EdicaoComNomeDeOutroCargoRetorna409() -> None:
    ctx = build_job_title_context()
    ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))
    other = ctx.service.create(ADMIN, JobTitleData(name="Camareira"))

    with pytest.raises(JobTitleAlreadyExistsError):
        ctx.service.update(ADMIN, other.job_title_id, JobTitleData(name="recepcionista"))


def test_EdicaoDeCargoInexistenteRetorna404() -> None:
    with pytest.raises(JobTitleNotFoundError):
        build_job_title_context().service.update(ADMIN, "inexistente", JobTitleData(name="X"))


def test_EdicaoSemPermissaoRetorna403() -> None:
    ctx = build_job_title_context()
    ctx.repository.save(make_job_title(1), NO_HISTORY)

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.update(
            principal_with(JOB_TITLES_READ), "job-title-1", JobTitleData(name="Novo")
        )

    assert error.value.required_permission == JOB_TITLES_UPDATE


def test_EdicaoGeraEventoDeAuditoria() -> None:
    ctx = build_job_title_context()
    created = ctx.service.create(ADMIN, JobTitleData(name="Recepcionista"))

    ctx.service.update(ADMIN, created.job_title_id, JobTitleData(name="Concierge"))

    assert [event.action for event in ctx.audit.list_events()] == [
        AuditAction.JOB_TITLE_CREATED,
        AuditAction.JOB_TITLE_UPDATED,
    ]
