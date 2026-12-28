"""Rotas da busca de tarefas: `searchTasks` e `listSearchAssignees` (SPEC-039, T012 e T027).

Registradas antes das rotas de `tasks.py`, para `search` nao virar o `taskId` de
`/tasks/{taskId}`. Os parametros nao vao para o log de acesso (`install_access_log_filter`)
nem para o log da busca (D9).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from tasks_api.api.dependencies import (
    get_access_token,
    get_correlation_id,
    get_list_search_assignees,
    get_search_tasks,
    require_permission,
)
from tasks_api.api.routes.tasks import API_PREFIX
from tasks_api.api.schemas import (
    SearchAssigneesQuery,
    SearchTasksQuery,
    present_assignee_options,
    present_task_search,
)
from tasks_api.api.validation import validate_query
from tasks_api.application.list_search_assignees import ListSearchAssignees
from tasks_api.application.search_tasks import SearchTasks
from tasks_api.domain.permissions import TASKS_READ, Principal

router = APIRouter(prefix=API_PREFIX, tags=["Busca"])

# `status` e o unico parametro que o contrato deixa repetir (`explode: true`).
REPEATABLE = frozenset({"status"})


@router.get("/tasks/search", operation_id="searchTasks", response_model=None)
def search_tasks(
    request: Request,
    principal: Annotated[Principal, Depends(require_permission(TASKS_READ))],
    use_case: Annotated[SearchTasks, Depends(get_search_tasks)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> JSONResponse:
    """Uma pagina da busca por texto e filtros, no que a pessoa ve (D3 a D8)."""

    query = validate_query(SearchTasksQuery, request, repeatable=REPEATABLE)
    view = use_case(
        principal,
        scope=query.scope,
        filters=query.to_filters(),
        page=query.page,
        page_size=query.pageSize,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return JSONResponse(content=present_task_search(view).to_json())


@router.get(
    "/tasks/search/assignees", operation_id="listSearchAssignees", response_model=None
)
def list_search_assignees(
    request: Request,
    principal: Annotated[Principal, Depends(require_permission(TASKS_READ))],
    use_case: Annotated[ListSearchAssignees, Depends(get_list_search_assignees)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> JSONResponse:
    """As pessoas do filtro de responsavel: so quem e responsavel do que a pessoa ve (D7)."""

    query = validate_query(SearchAssigneesQuery, request)
    view = use_case(
        principal,
        scope=query.scope,
        search=query.search,
        page=query.page,
        page_size=query.pageSize,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return JSONResponse(content=present_assignee_options(view).to_json())
