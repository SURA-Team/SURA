"""Caso de uso `listTeamMemberTasks`: as tarefas de uma pessoa da equipe (SPEC-038, T026; D5).

So para o gestor da pessoa agora: quem nao e gestor de ninguem recebe HTTP 403
`TASK_TEAM_NOT_MANAGER`; a pessoa fora da equipe, ou inexistente, HTTP 404 `TASK_NOT_FOUND`,
sem distinguir os casos (D6).

A lista e a de Minhas tarefas da pessoa no bloco "Recebidas": as tarefas atribuidas a ela
por outra pessoa, sem os lembretes dela, com os mesmos grupos, ordem, contagens e paginas de
`listMyTasks`, e quem criou em cada item. O gestor so le.
"""

from __future__ import annotations

from tasks_api.application.errors import TaskNotFoundError
from tasks_api.application.list_my_tasks import ListMyTasks, TaskListPageView
from tasks_api.application.team_scope import TeamScope
from tasks_api.domain.my_tasks import TaskBox, TaskSection
from tasks_api.domain.permissions import Principal


class ListTeamMemberTasks:
    def __init__(self, team: TeamScope, list_my_tasks: ListMyTasks) -> None:
        self._team = team
        self._list = list_my_tasks

    def __call__(
        self,
        principal: Principal,
        user_id: str,
        *,
        section: TaskSection,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> TaskListPageView:
        manager_id = principal.user_id
        assert manager_id is not None, "get_principal recusa o token sem usuario"
        if not self._team.manages(manager_id, user_id, correlation_id):
            raise TaskNotFoundError

        member = Principal(user_id=user_id, permissions=())
        return self._list(
            member,
            box=TaskBox.RECEIVED,
            section=section,
            page=page,
            page_size=page_size,
            correlation_id=correlation_id,
        )
