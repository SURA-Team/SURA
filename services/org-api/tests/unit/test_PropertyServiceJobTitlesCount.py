"""`jobTitlesCount` da propriedade (TASK-ORG-010, criterio 5).

Cargos distintos de quem tem vinculo oficial na propriedade, vindos do Servico de Usuarios
(`listPropertyJobTitles`), sem os inativos do catalogo e sem filtro pelo setor.
"""

from __future__ import annotations

import pytest
from job_title_fixtures import make_job_title
from property_fixtures import ADMIN, ServiceContext, build_context, property_data

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitleStatus


@pytest.fixture
def ctx() -> ServiceContext:
    context = build_context()
    context.job_titles.save(make_job_title(1, "Recepcionista"), NO_HISTORY)
    context.job_titles.save(make_job_title(2, "Camareira"), NO_HISTORY)
    context.job_titles.save(make_job_title(3, "Mensageiro", status=JobTitleStatus.INACTIVE), NO_HISTORY)
    return context


def test_CA5_ContaOsCargosDistintosAtivosDeQuemTemVinculoOficial(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    property_id = created.property.property_id
    # O Servico de Usuarios ja devolve cada cargo uma vez; o inativo fica de fora aqui.
    ctx.property_job_titles.job_titles[property_id] = ("job-title-1", "job-title-2", "job-title-3")

    view = ctx.service.get(ADMIN, property_id)

    assert view.job_titles_count == 2


def test_CA5_CargoRepetidoNaRespostaContaUmaVez(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    property_id = created.property.property_id
    ctx.property_job_titles.job_titles[property_id] = ("job-title-1", "job-title-1")

    assert ctx.service.get(ADMIN, property_id).job_titles_count == 1


def test_CA5_CargoForaDoCatalogoNaoConta(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    property_id = created.property.property_id
    ctx.property_job_titles.job_titles[property_id] = ("job-title-1", "cargo-inexistente")

    assert ctx.service.get(ADMIN, property_id).job_titles_count == 1


def test_CA5_PropriedadeSemVinculoContaZeroENaoFixo(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    assert ctx.service.get(ADMIN, created.property.property_id).job_titles_count == 0


def test_CA5_SemServicoDeUsuariosAPropriedadeSaiSemContagemDeCargos(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    ctx.property_job_titles.available = False

    view = ctx.service.get(ADMIN, created.property.property_id)

    assert view.job_titles_count is None
    assert view.property == created.property


def test_CA5_ListagemConsultaOsCargosDaPaginaEmUmaChamada(ctx: ServiceContext) -> None:
    first = ctx.service.create(ADMIN, property_data(name="Hotel A", document="11111111000111"))
    second = ctx.service.create(ADMIN, property_data(name="Hotel B", document="22222222000122"))
    ctx.property_job_titles.job_titles[first.property.property_id] = ("job-title-2",)
    ctx.property_job_titles.calls.clear()

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    assert [view.job_titles_count for view in result.items] == [1, 0]
    assert ctx.property_job_titles.calls == [
        [first.property.property_id, second.property.property_id]
    ]
