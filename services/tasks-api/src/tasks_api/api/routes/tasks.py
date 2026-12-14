"""Rotas do contrato de Gerenciamento de Tarefas: `createTask`, `getTask` (T040) e
`listAssigneeOptions` (T059), da SPEC-035, e `listMyTasks` (T028), `changeTaskStatus`
(T037), `updateTask` (T048), `returnTask` (T057) e `deleteTask` (T066), da SPEC-036."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Header, Path, Request, Response, status
from fastapi.responses import JSONResponse

from tasks_api.api.dependencies import (
    IfMatchDep,
    get_access_token,
    get_change_task_status,
    get_clock,
    get_correlation_id,
    get_create_task,
    get_delete_task,
    get_get_task,
    get_list_assignee_options,
    get_list_my_tasks,
    get_return_task,
    get_tasks_settings,
    get_update_task,
    require_permission,
)
from tasks_api.api.etag import format_etag
from tasks_api.api.schemas import (
    AssigneeOptionsQuery,
    ListMyTasksQuery,
    TaskInput,
    TaskReturnInput,
    TaskStatusInput,
    TaskUpdateInput,
    present_assignee_options,
    present_my_tasks,
    present_task,
)
from tasks_api.api.validation import NoQuery, validate_query
from tasks_api.application.change_task_status import ChangeTaskStatus
from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.application.delete_task import DeleteTask
from tasks_api.application.get_task import GetTask
from tasks_api.application.list_assignee_options import ListAssigneeOptions
from tasks_api.application.list_my_tasks import ListMyTasks
from tasks_api.application.return_task import ReturnTask
from tasks_api.application.update_task import UpdateTask
from tasks_api.domain.permissions import (
    TASKS_CREATE,
    TASKS_READ,
    TASKS_UPDATE,
    Principal,
)
from tasks_api.settings import TasksSettings

API_PREFIX = "/api/v1"
router = APIRouter(prefix=API_PREFIX, tags=["Tarefas"])

CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
SettingsDep = Annotated[TasksSettings, Depends(get_tasks_settings)]
ClockDep = Annotated[Callable[[], datetime], Depends(get_clock)]


@router.get("/tasks", operation_id="listMyTasks", response_model=None)
def list_my_tasks(
    request: Request,
    principal: Annotated[Principal, Depends(require_permission(TASKS_READ))],
    use_case: Annotated[ListMyTasks, Depends(get_list_my_tasks)],
    correlation_id: CorrelationIdDep,
) -> JSONResponse:
    """Uma pagina de um bloco de Minhas tarefas, com as contagens dele (SPEC-036, D3)."""

    query = validate_query(ListMyTasksQuery, request)
    view = use_case(
        principal,
        box=query.box,
        section=query.section,
        page=query.page,
        page_size=query.pageSize,
        correlation_id=correlation_id,
    )
    return JSONResponse(content=present_my_tasks(view).to_json())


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
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: CorrelationIdDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> JSONResponse:
    """A tarefa, so para quem criou e para o responsavel; para os demais, 404 (D4).

    Vai com as pessoas da tarefa, quando Usuarios responde (SPEC-036, D10 e D23). O `ETag`
    e a versao que o cliente devolve em `If-Match` nas alteracoes (SPEC-036, D4).
    """

    validate_query(NoQuery, request)
    view = use_case(
        principal, task_id, access_token=access_token, correlation_id=correlation_id
    )
    envelope = present_task(
        view.task, now=clock(), time_zone=settings.time_zone, people=view.people
    )
    return JSONResponse(
        content=envelope.to_json(), headers={"ETag": format_etag(view.task.version)}
    )


@router.patch("/tasks/{taskId}", operation_id="updateTask", response_model=None)
def update_task(
    request: Request,
    task_id: Annotated[str, Path(alias="taskId", min_length=1, max_length=64)],
    body: Annotated[TaskUpdateInput, Body()],
    expected_version: IfMatchDep,
    principal: Annotated[Principal, Depends(require_permission(TASKS_UPDATE))],
    use_case: Annotated[UpdateTask, Depends(get_update_task)],
    correlation_id: CorrelationIdDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> JSONResponse:
    """Edita os campos enviados, so para quem criou (SPEC-036, D6); responde sem as pessoas
    (D18)."""

    validate_query(NoQuery, request)
    task = use_case(
        principal,
        task_id,
        body.to_command(),
        expected_version=expected_version,
        correlation_id=correlation_id,
    )
    return JSONResponse(
        content=present_task(task, now=clock(), time_zone=settings.time_zone).to_json(),
        headers={"ETag": format_etag(task.version)},
    )


@router.delete("/tasks/{taskId}", operation_id="deleteTask", response_model=None)
def delete_task(
    request: Request,
    task_id: Annotated[str, Path(alias="taskId", min_length=1, max_length=64)],
    expected_version: IfMatchDep,
    principal: Annotated[Principal, Depends(require_permission(TASKS_UPDATE))],
    use_case: Annotated[DeleteTask, Depends(get_delete_task)],
    correlation_id: CorrelationIdDep,
) -> Response:
    """Exclui o lembrete, so para quem o criou (SPEC-036, D9)."""

    validate_query(NoQuery, request)
    use_case(
        principal,
        task_id,
        expected_version=expected_version,
        correlation_id=correlation_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/tasks/{taskId}/status", operation_id="changeTaskStatus", response_model=None)
def change_task_status(
    request: Request,
    task_id: Annotated[str, Path(alias="taskId", min_length=1, max_length=64)],
    body: Annotated[TaskStatusInput, Body()],
    expected_version: IfMatchDep,
    principal: Annotated[Principal, Depends(require_permission(TASKS_UPDATE))],
    use_case: Annotated[ChangeTaskStatus, Depends(get_change_task_status)],
    correlation_id: CorrelationIdDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> JSONResponse:
    """Muda o andamento, conclui ou reabre (SPEC-036, D7); responde sem as pessoas (D18)."""

    validate_query(NoQuery, request)
    task = use_case(
        principal,
        task_id,
        body.status,
        expected_version=expected_version,
        correlation_id=correlation_id,
    )
    return JSONResponse(
        content=present_task(task, now=clock(), time_zone=settings.time_zone).to_json(),
        headers={"ETag": format_etag(task.version)},
    )


@router.post("/tasks/{taskId}/return", operation_id="returnTask", response_model=None)
def return_task(
    request: Request,
    task_id: Annotated[str, Path(alias="taskId", min_length=1, max_length=64)],
    body: Annotated[TaskReturnInput, Body()],
    expected_version: IfMatchDep,
    principal: Annotated[Principal, Depends(require_permission(TASKS_UPDATE))],
    use_case: Annotated[ReturnTask, Depends(get_return_task)],
    correlation_id: CorrelationIdDep,
) -> Response:
    """Devolve a tarefa a quem criou (SPEC-036, D5); 204, porque quem devolveu deixa de
    ve-la."""

    validate_query(NoQuery, request)
    use_case(
        principal,
        task_id,
        body.reason,
        expected_version=expected_version,
        correlation_id=correlation_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
