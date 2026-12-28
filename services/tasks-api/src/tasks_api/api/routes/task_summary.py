"""Rota interna `getTaskSummary` do contrato de Gerenciamento de Tarefas (SPEC-030, T073).

So o Servico de Chat chama, com o token de servico (ADR-031). Sem permissao de usuario: o
chamador e o servico.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import JSONResponse

from tasks_api.api.dependencies import get_unit_of_work
from tasks_api.api.internal_auth import require_internal_consumer
from tasks_api.api.routes.tasks import API_PREFIX
from tasks_api.api.schemas import present_task_summary
from tasks_api.api.validation import NoQuery, validate_query
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.task_summary import GetTaskSummary

router = APIRouter(prefix=API_PREFIX, tags=["Interno"])


def get_get_task_summary(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> GetTaskSummary:
    return GetTaskSummary(unit_of_work)


@router.get("/tasks/{taskId}/summary", operation_id="getTaskSummary", response_model=None)
def get_task_summary(
    request: Request,
    task_id: Annotated[str, Path(alias="taskId", min_length=1, max_length=64)],
    caller: Annotated[str | None, Depends(require_internal_consumer("getTaskSummary"))],
    use_case: Annotated[GetTaskSummary, Depends(get_get_task_summary)],
) -> JSONResponse:
    """O titulo, quem criou, quando e a origem; 404 `TASK_NOT_FOUND` para o resto."""

    del caller
    validate_query(NoQuery, request)
    return JSONResponse(content=present_task_summary(use_case(task_id)))
