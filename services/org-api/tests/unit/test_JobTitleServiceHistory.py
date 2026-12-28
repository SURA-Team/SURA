"""Historico do cargo (SPEC-012, T011; cenarios 1.2, 1.3 e 1.9; research D3, D5 e D6)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from history_support import history_names, history_summary
from job_title_fixtures import (
    ADMIN,
    BASE_TIME,
    JobTitleContext,
    build_job_title_context,
)

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.history import HistoryActor
from org_api.domain.job_title import JobTitleData


@pytest.fixture
def ctx() -> JobTitleContext:
    return build_job_title_context()


def _created(ctx: JobTitleContext, name: str = "Recepcionista") -> str:
    return ctx.service.create(ADMIN, JobTitleData(name=name, description="Atende.")).job_title_id


def test_CadastroGravaCreatedComAutorEInstante(ctx: JobTitleContext) -> None:
    job_title_id = _created(ctx)

    (entry,) = ctx.history.entries
    assert history_summary([entry]) == [(job_title_id, "created", None, {})]
    assert (entry.actor, entry.occurred_at) == (HistoryActor("user-1", "Nome user-1"), BASE_TIME)


def test_EdicaoGravaONomeEADescricaoMudados(ctx: JobTitleContext) -> None:
    job_title_id = _created(ctx)

    ctx.service.update(ADMIN, job_title_id, JobTitleData(name="Concierge", description=None))

    assert history_summary(ctx.history.entries[1:]) == [
        (
            job_title_id,
            "updated",
            None,
            {"name": ("Recepcionista", "Concierge"), "description": ("Atende.", None)},
        )
    ]


def test_EdicaoSemMudancaNaoGravaItem(ctx: JobTitleContext) -> None:
    job_title_id = _created(ctx)

    ctx.service.update(
        ADMIN, job_title_id, JobTitleData(name="Recepcionista", description="Atende.")
    )

    assert len(ctx.history.entries) == 1


def test_EdicaoComparaComOCargoGravadoENaoComOLido(
    ctx: JobTitleContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    job_title_id = _created(ctx)
    read_owner = ctx.repository.get_by_name_key

    def edit_in_between(name_key: str):  # type: ignore[no-untyped-def]
        # Outra pessoa edita e inativa o cargo entre a leitura e a gravacao.
        monkeypatch.undo()
        stored = ctx.repository.get_by_id(job_title_id)
        assert stored is not None
        ctx.repository.save(
            replace(stored, data=JobTitleData(name="Atendente")).inactivate(), NO_HISTORY
        )
        return read_owner(name_key)

    monkeypatch.setattr(ctx.repository, "get_by_name_key", edit_in_between)

    updated = ctx.service.update(ADMIN, job_title_id, JobTitleData(name="Concierge"))

    assert ctx.history.entries[-1].changes[0].previous_value == "Atendente"
    # So o nome e a descricao sao trocados: a inativacao da outra pessoa permanece.
    assert not updated.is_active


def test_InativacaoEReativacaoGravamUmItemSemCampos(ctx: JobTitleContext) -> None:
    job_title_id = _created(ctx)

    ctx.service.inactivate(ADMIN, job_title_id)
    ctx.service.activate(ADMIN, job_title_id)

    assert history_summary(ctx.history.entries[1:]) == [
        (job_title_id, "inactivated", None, {}),
        (job_title_id, "activated", None, {}),
    ]


def test_CargoSuperiorGravaLinksChangedComONomeDeCadaUm(ctx: JobTitleContext) -> None:
    manager, director, child = (_created(ctx, name) for name in ("Gerente", "Diretor", "Auxiliar"))

    ctx.service.update_parent(ADMIN, child, manager)
    ctx.service.update_parent(ADMIN, child, director)
    ctx.service.update_parent(ADMIN, child, None)

    entries = ctx.history.entries[3:]
    assert history_summary(entries) == [
        (child, "linksChanged", None, {"parentJobTitleId": (None, manager)}),
        (child, "linksChanged", None, {"parentJobTitleId": (manager, director)}),
        (child, "linksChanged", None, {"parentJobTitleId": (director, None)}),
    ]
    assert [history_names(entry, "parentJobTitleId") for entry in entries] == [
        ([], ["Gerente"]),
        (["Gerente"], ["Diretor"]),
        (["Diretor"], []),
    ]


def test_MesmoCargoSuperiorNaoGravaItem(ctx: JobTitleContext) -> None:
    manager, child = _created(ctx, "Gerente"), _created(ctx, "Auxiliar")
    ctx.service.update_parent(ADMIN, child, manager)
    before = len(ctx.history.entries)

    ctx.service.update_parent(ADMIN, child, manager)

    assert len(ctx.history.entries) == before


def test_ExclusaoDoCargoNaoGravaItemDele(ctx: JobTitleContext) -> None:
    job_title_id = _created(ctx)

    ctx.service.delete(ADMIN, job_title_id)

    assert [entry.action.value for entry in ctx.history.entries] == ["created"]
