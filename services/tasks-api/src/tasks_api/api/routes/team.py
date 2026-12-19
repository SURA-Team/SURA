"""Rotas do Painel da equipe: `getTeamAccess`, `getTeamPanel` e `listTeamMemberTasks`
(SPEC-038, T019 e T026).

Registradas antes das rotas de `tasks.py`, para `team` nao virar o `taskId` de
`/tasks/{taskId}`. Quem nao e gestor de ninguem recebe HTTP 403 `TASK_TEAM_NOT_MANAGER` no
painel e nas tarefas da pessoa, e `isManager` falso no acesso (D6 e D7).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import JSONResponse

from tasks_api.api.dependencies import (
    get_access_token,
    get_correlation_id,
    get_get_team_access,
    get_get_team_panel,
    get_list_team_member_tasks,
    require_permission,
)
from tasks_api.api.routes.tasks import API_PREFIX
from tasks_api.api.schemas import (
    TeamMemberTasksQuery,
    TeamPanelQuery,
    present_my_tasks,
    present_team_access,
    present_team_panel,
)
from tasks_api.api.validation import NoQuery, validate_query
from tasks_api.application.get_team_access import GetTeamAccess
from tasks_api.application.get_team_panel import GetTeamPanel
from tasks_api.application.list_team_member_tasks import ListTeamMemberTasks
from tasks_api.domain.permissions import TASKS_READ, Principal

router = APIRouter(prefix=API_PREFIX, tags=["Equipe"])

ReaderDep = Annotated[Principal, Depends(require_permission(TASKS_READ))]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]


@router.get("/tasks/team/access", operation_id="getTeamAccess", response_model=None)
def get_team_access(
    request: Request,
    principal: ReaderDep,
    use_case: Annotated[GetTeamAccess, Depends(get_get_team_access)],
    correlation_id: CorrelationIdDep,
) -> JSONResponse:
    """Se quem pede e gestor de alguma equipe, para a entrada do painel (TAR 38.07)."""

    validate_query(NoQuery, request)
    is_manager = use_case(principal, correlation_id=correlation_id)
    return JSONResponse(content=present_team_access(is_manager).to_json())


@router.get("/tasks/team", operation_id="getTeamPanel", response_model=None)
def get_team_panel(
    request: Request,
    principal: ReaderDep,
    use_case: Annotated[GetTeamPanel, Depends(get_get_team_panel)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: CorrelationIdDep,
) -> JSONResponse:
    """Indicadores, unidades e pessoas da equipe, com o filtro opcional (D4, D9)."""

    query = validate_query(TeamPanelQuery, request)
    view = use_case(
        principal,
        property_id=query.propertyId,
        sector_id=query.sectorId,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return JSONResponse(content=present_team_panel(view).to_json())


@router.get(
    "/tasks/team/members/{userId}/tasks",
    operation_id="listTeamMemberTasks",
    response_model=None,
)
def list_team_member_tasks(
    request: Request,
    user_id: Annotated[str, Path(alias="userId", min_length=1, max_length=64)],
    principal: ReaderDep,
    use_case: Annotated[ListTeamMemberTasks, Depends(get_list_team_member_tasks)],
    correlation_id: CorrelationIdDep,
) -> JSONResponse:
    """As tarefas atribuidas a uma pessoa da equipe, so para leitura (D5)."""

    query = validate_query(TeamMemberTasksQuery, request)
    view = use_case(
        principal,
        user_id,
        section=query.section,
        page=query.page,
        page_size=query.pageSize,
        correlation_id=correlation_id,
    )
    return JSONResponse(content=present_my_tasks(view).to_json())
