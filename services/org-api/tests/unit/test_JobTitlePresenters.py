"""Formato `JobTitle` do contrato nas respostas."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

from job_title_fixtures import make_job_title

from org_api.api.job_title_presenters import present_job_title, present_job_title_list
from org_api.application.aggregates import OMITTED
from org_api.application.job_title_service import JobTitleIndicators, JobTitleListResult
from org_api.domain.job_title import JobTitleStatus


def test_CargoComDescricaoTemTodosOsCampos() -> None:
    body = present_job_title(make_job_title(1, name="Recepcionista", description="Atende."))

    assert body == {
        "id": "job-title-1",
        "code": "CAR-0001",
        "name": "Recepcionista",
        "description": "Atende.",
        "status": "active",
        "parentJobTitleId": None,
        "updatedAt": "2026-10-14T09:01:00Z",
    }


def test_CargoAbaixoDeOutroApresentaOSuperior() -> None:
    job_title = replace(make_job_title(1), parent_job_title_id="job-title-2")

    assert present_job_title(job_title)["parentJobTitleId"] == "job-title-2"


def test_CargoSemDescricaoOmiteOCampo() -> None:
    assert "description" not in present_job_title(make_job_title(1))


def test_CargoInativoApresentaASituacao() -> None:
    assert present_job_title(make_job_title(1, status=JobTitleStatus.INACTIVE))["status"] == (
        "inactive"
    )


def test_UpdatedAtDoCargoRecemCriadoEIgualACriacaoEmUtcComZ() -> None:
    job_title = make_job_title(1)

    assert job_title.updated_at == job_title.created_at
    assert present_job_title(job_title)["updatedAt"] == "2026-10-14T09:01:00Z"


def test_UpdatedAtConverteOutroFusoParaUtc() -> None:
    local = datetime(2026, 10, 14, 6, 30, 15, tzinfo=timezone(timedelta(hours=-3)))
    job_title = replace(make_job_title(1), updated_at=local)

    assert present_job_title(job_title)["updatedAt"] == "2026-10-14T09:30:15Z"


def test_UpdatedAtSemFusoETratadoComoUtc() -> None:
    # Sem fuso de proposito: o banco pode devolver o instante sem `tzinfo`.
    naive = datetime(2026, 10, 15, 12, 0)  # noqa: DTZ001
    job_title = replace(make_job_title(1), updated_at=naive)

    assert present_job_title(job_title)["updatedAt"] == "2026-10-15T12:00:00Z"


def test_ListagemTemItensEPaginacao() -> None:
    result = JobTitleListResult(
        items=(make_job_title(1), make_job_title(2)),
        page=1,
        page_size=20,
        total_items=2,
        total_pages=1,
        indicators=JobTitleIndicators(2, 0, OMITTED),
        collaborators=OMITTED,
    )

    body = present_job_title_list(result)

    assert [item["id"] for item in body["items"]] == ["job-title-1", "job-title-2"]
    assert body["pagination"] == {"page": 1, "pageSize": 20, "totalItems": 2, "totalPages": 1}
    assert body["indicators"] == {"activeCount": 2, "inactiveCount": 0, "totalCount": 2}
