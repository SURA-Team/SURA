"""Rotas `createTask`, `getTask` (T040) e `listAssigneeOptions` (T059) do contrato de
Gerenciamento de Tarefas."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Header, Path, Request, status
from fastapi.responses import JSONResponse

from tasks_api.api.dependencies import (
    get_access_token,
    get_clock,
    get_correlation_id,
    get_create_task,
    get_get_task,
    get_list_assignee_options,
    get_tasks_settings,
    require_permission,
)
from tasks_api.api.etag import format_etag
from tasks_api.api.schemas import (
    AssigneeOptionsQuery,
    TaskInput,
    present_assignee_options,
    present_task,
)
from tasks_api.api.validation import NoQuery, validate_query
from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.application.get_task import GetTask
from tasks_api.application.list_assignee_options import ListAssigneeOptions
from tasks_api.domain.permissions import TASKS_CREATE, TASKS_READ, Principal
from tasks_api.settings import TasksSettings

API_PREFIX = "/api/v1"
router = APIRouter(prefix=API_PREFIX, tags=["Tarefas"])

CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
SettingsDep = Annotated[TasksSettings, Depends(get_tasks_settings)]
ClockDep = Annotated[Callable[[], datetime], Depends(get_clock)]


@router.post("/tasks", operation_id="createTask", response_model=None)
def create_task(
    request: Request,
    body: Annotated[TaskInput, Body()],
    idempotency_key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=1, max_length=255)
    ],
    principal: Annotated[Principal, Depends(require_permission(TASKS_CREATE))],
    use_case: Annotated[CreateTask, Depends(get_create_task)],
    correlation_id: CorrelationIdDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> JSONResponse:
    """Cria a tarefa ou o lembrete (201); o pedido repetido devolve a ja criada (200, D8)."""

    validate_query(NoQuery, request)
    result = use_case(
        principal,
        CreateTaskCommand(
            title=body.title,
            idempotency_key=idempotency_key,
            description=body.description,
            assignee_id=body.assigneeId,
            due_date=body.dueDate,
            due_time=body.dueTime,
            source=body.source.to_domain() if body.source is not None else None,
        ),
        correlation_id=correlation_id,
    )
    content = present_task(result.task, now=clock(), time_zone=settings.time_zone).to_json()
    if not result.created:
        return JSONResponse(status_code=status.HTTP_200_OK, content=content)
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content=content,
        headers={"Location": f"{API_PREFIX}/tasks/{result.task.id}"},
    )


# Antes de `/tasks/{taskId}`, para `assignee-options` nao virar identificador de tarefa.
@router.get("/tasks/assignee-options", operation_id="listAssigneeOptions", response_model=None)
def list_assignee_options(
    request: Request,
    principal: Annotated[Principal, Depends(require_permission(TASKS_CREATE))],
    use_case: Annotated[ListAssigneeOptions, Depends(get_list_assignee_options)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: CorrelationIdDep,
) -> JSONResponse:
    """Colegas ativos da propriedade de quem pede, sem ele mesmo (D5)."""

    query = validate_query(AssigneeOptionsQuery, request)
    view = use_case(
        principal,
        search=query.search,
        page=query.page,
        page_size=query.pageSize,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return JSONResponse(content=present_assignee_options(view).to_json())


@router.get("/tasks/{taskId}", operation_id="getTask", response_model=None)
def get_task(
    request: Request,
    task_id: Annotated[str, Path(alias="taskId", min_length=1, max_length=64)],
    principal: Annotated[Principal, Depends(require_permission(TASKS_READ))],
    use_case: Annotated[GetTask, Depends(get_get_task)],
    correlation_id: CorrelationIdDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> JSONResponse:
    """A tarefa, so para quem criou e para o responsavel; para os demais, 404 (D4).

    O `ETag` e a versao que o cliente devolve em `If-Match` nas alteracoes (SPEC-036, D4).
    """

    validate_query(NoQuery, request)
    task = use_case(principal, task_id, correlation_id=correlation_id)
    return JSONResponse(
        content=present_task(task, now=clock(), time_zone=settings.time_zone).to_json(),
        headers={"ETag": format_etag(task.version)},
    )
