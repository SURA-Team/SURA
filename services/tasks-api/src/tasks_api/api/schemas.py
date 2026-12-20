"""Entradas e saidas de Tarefas, em camelCase (ADR-010), iguais as do contrato (T039).

Campo desconhecido e `null` explicito sao recusados (`additionalProperties: false` e
campos sem `nullable` no contrato). Os campos opcionais ausentes nao vao na resposta.
O titulo e conferido pelo dominio, que retira os espacos das pontas antes de medir.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, date, datetime, time
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from tasks_api.api.validation import StrictModel
from tasks_api.application.errors import InvalidFieldError
from tasks_api.application.get_team_panel import TeamPanelView
from tasks_api.application.list_assignee_options import AssigneeOptionPageView
from tasks_api.application.list_my_tasks import TaskListItemView, TaskListPageView
from tasks_api.application.search_tasks import TaskSearchItemView, TaskSearchPageView
from tasks_api.application.task_people import TaskPersonView
from tasks_api.application.update_task import UpdateTaskCommand
from tasks_api.domain.my_tasks import TaskBox, TaskSection
from tasks_api.domain.search_text import search_terms
from tasks_api.domain.task import (
    DESCRIPTION_MAX_LENGTH,
    REASON_EMPTY_UPDATE,
    REASON_INVALID_FORMAT,
    REASON_REQUIRED,
    DueGroup,
    SourceType,
    TaskSource,
    TaskStatus,
    is_overdue,
    is_returned,
)
from tasks_api.domain.task import Task as DomainTask
from tasks_api.domain.task_search import (
    SearchBox,
    SearchDue,
    SearchFilters,
    SearchScope,
    SearchStatus,
)

IdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=64)]
DueDate = Annotated[
    str,
    StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$"),
    AfterValidator(date.fromisoformat),
]
DueTime = Annotated[
    str,
    StringConstraints(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$"),
    AfterValidator(time.fromisoformat),
]


class TaskSourceInput(StrictModel):
    """`TaskSource`: so a referencia a mensagem do Chat (D9)."""

    type: Literal["chatMessage"]
    conversationId: IdentifierStr
    messageId: IdentifierStr

    def to_domain(self) -> TaskSource:
        return TaskSource(
            type=SourceType(self.type),
            conversation_id=self.conversationId,
            message_id=self.messageId,
        )


class TaskInput(StrictModel):
    """`TaskInput` do contrato."""

    title: str
    description: Annotated[str, StringConstraints(max_length=DESCRIPTION_MAX_LENGTH)] | None = None
    assigneeId: IdentifierStr | None = None
    dueDate: DueDate | None = None
    dueTime: DueTime | None = None
    source: TaskSourceInput | None = None

    @field_validator("description", "assigneeId", "dueDate", "dueTime", "source", mode="before")
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        # Ausente e permitido; `null` explicito nao (o contrato nao declara `nullable`).
        if value is None:
            raise ValueError("Valor nulo nao e aceito.")
        return value


class TaskStatusInput(StrictModel):
    """`TaskStatusInput` do contrato (`changeTaskStatus`; SPEC-036, T037)."""

    status: TaskStatus


class TaskUpdateInput(StrictModel):
    """`TaskUpdateInput` do contrato (`updateTask`; SPEC-036, T048).

    So os campos enviados mudam: o ausente fica fora de `model_fields_set`, e o `null`, que
    so a descricao e o prazo aceitam, limpa o campo.
    """

    title: str | None = None
    description: Annotated[str, StringConstraints(max_length=DESCRIPTION_MAX_LENGTH)] | None = None
    assigneeId: IdentifierStr | None = None
    dueDate: DueDate | None = None
    dueTime: DueTime | None = None

    @field_validator("title", "assigneeId", mode="before")
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("Valor nulo nao e aceito.")
        return value

    @model_validator(mode="after")
    def _not_empty(self) -> TaskUpdateInput:
        # `minProperties: 1` do contrato.
        if not self.model_fields_set:
            raise PydanticCustomError(REASON_EMPTY_UPDATE, "Nenhum campo informado.")
        return self

    def to_command(self) -> UpdateTaskCommand:
        names = {
            "title": "title",
            "description": "description",
            "assigneeId": "assignee_id",
            "dueDate": "due_date",
            "dueTime": "due_time",
        }
        return UpdateTaskCommand(
            **{names[field]: getattr(self, field) for field in self.model_fields_set}
        )


class TaskReturnInput(StrictModel):
    """`TaskReturnInput` do contrato (`returnTask`; SPEC-036, T057).

    O tamanho e conferido pelo dominio, depois de retirar os espacos das pontas, como no
    titulo: o motivo vazio vira `required`.
    """

    reason: str


class TaskSourceOutput(BaseModel):
    type: Literal["chatMessage"]
    conversationId: str
    messageId: str


class TaskPerson(BaseModel):
    """`TaskPerson` do contrato: nome e, no detalhe, cargo e foto."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    jobTitleName: str | None = None
    photoUrl: str | None = None


class TaskReturnInfo(BaseModel):
    """`TaskReturnInfo` do contrato: a devolucao vigente (SPEC-036, D5)."""

    model_config = ConfigDict(extra="forbid")

    returnedById: str
    returnedBy: TaskPerson | None = None
    returnedAt: str
    reason: str


class Task(BaseModel):
    """`Task` do contrato; `reminder`, `returned` e `overdue` sao calculados na leitura."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    description: str | None = None
    status: Literal["todo", "inProgress", "done"]
    reminder: bool
    returned: bool
    returnInfo: TaskReturnInfo | None = None
    createdById: str
    # Ausente na tarefa devolvida.
    assigneeId: str | None = None
    createdBy: TaskPerson | None = None
    assignee: TaskPerson | None = None
    dueDate: str | None = None
    dueTime: str | None = None
    overdue: bool
    source: TaskSourceOutput | None = None
    createdAt: str
    completedAt: str | None = None
    version: int


class TaskEnvelope(BaseModel):
    """`TaskEnvelope` do contrato."""

    success: Literal[True] = True
    data: Task

    def to_json(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


def present_task(
    task: DomainTask,
    *,
    now: datetime,
    time_zone: str,
    people: Mapping[str, TaskPersonView] | None = None,
) -> TaskEnvelope:
    """Monta a resposta da tarefa, com o atraso no fuso de `TASKS_TIME_ZONE` (D7).

    `people` so vem do detalhe: a criacao e as alteracoes respondem sem as pessoas
    (SPEC-036, D18).
    """

    people = people or {}
    source = (
        TaskSourceOutput(
            type="chatMessage",
            conversationId=task.source.conversation_id,
            messageId=task.source.message_id,
        )
        if task.source is not None
        else None
    )
    return TaskEnvelope(
        data=Task(
            id=task.id,
            title=task.title,
            description=task.description,
            status=_STATUS[task.status],
            reminder=task.reminder,
            returned=is_returned(task),
            returnInfo=_return_info(task, people),
            createdById=task.created_by,
            assigneeId=task.assignee_id,
            createdBy=_person(people.get(task.created_by)),
            assignee=_person(people.get(task.assignee_id or "")),
            dueDate=task.due_date.isoformat() if task.due_date else None,
            dueTime=task.due_time.strftime("%H:%M") if task.due_time else None,
            overdue=is_overdue(task, now, time_zone),
            source=source,
            createdAt=_timestamp(task.created_at),
            completedAt=_timestamp(task.completed_at) if task.completed_at else None,
            version=task.version,
        )
    )


def _return_info(
    task: DomainTask, people: Mapping[str, TaskPersonView]
) -> TaskReturnInfo | None:
    if not is_returned(task):
        return None
    # As restricoes do banco garantem os tres dados na tarefa sem responsavel.
    assert task.returned_by is not None
    assert task.returned_at is not None
    assert task.return_reason is not None
    return TaskReturnInfo(
        returnedById=task.returned_by,
        returnedBy=_person(people.get(task.returned_by)),
        returnedAt=_timestamp(task.returned_at),
        reason=task.return_reason,
    )


_STATUS: dict[TaskStatus, Literal["todo", "inProgress", "done"]] = {
    TaskStatus.TODO: "todo",
    TaskStatus.IN_PROGRESS: "inProgress",
    TaskStatus.DONE: "done",
}


def _timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


# `listAssigneeOptions` (T059)

# `int32` do contrato: o maior valor de `page`.
MAX_PAGE = 2_147_483_647
ASSIGNEE_OPTIONS_PAGE_SIZE = 50


class AssigneeOptionsQuery(StrictModel):
    """Parametros de `listAssigneeOptions`: `search` de 2 a 100 caracteres, `page` a
    partir de 1 e `pageSize` de 1 a 100, com padrao de 50."""

    search: Annotated[str, StringConstraints(min_length=2, max_length=100)] | None = None
    page: int = Field(default=1, ge=1, le=MAX_PAGE)
    pageSize: int = Field(default=ASSIGNEE_OPTIONS_PAGE_SIZE, ge=1, le=100)


class AssigneeOption(BaseModel):
    """`AssigneeOption` do contrato."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    jobTitleName: str | None = None
    photoUrl: str | None = None


class Pagination(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int
    pageSize: int
    totalItems: int
    totalPages: int


class AssigneeOptionData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AssigneeOption]
    pagination: Pagination


class AssigneeOptionPage(BaseModel):
    """`AssigneeOptionPage` do contrato."""

    success: Literal[True] = True
    data: AssigneeOptionData

    def to_json(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


def present_assignee_options(view: AssigneeOptionPageView) -> AssigneeOptionPage:
    return AssigneeOptionPage(
        data=AssigneeOptionData(
            items=[
                AssigneeOption(
                    id=item.id,
                    name=item.name,
                    jobTitleName=item.job_title_name,
                    photoUrl=item.photo_url,
                )
                for item in view.items
            ],
            pagination=Pagination(
                page=view.page,
                pageSize=view.page_size,
                totalItems=view.total_items,
                totalPages=view.total_pages,
            ),
        )
    )


# `listMyTasks` (SPEC-036, T028)

MY_TASKS_PAGE_SIZE = 50


class ListMyTasksQuery(StrictModel):
    """Parametros de `listMyTasks`: `box` obrigatorio, `section` com padrao `open`, `page` a
    partir de 1 e `pageSize` de 1 a 100, com padrao de 50."""

    box: TaskBox
    section: TaskSection = TaskSection.OPEN
    page: int = Field(default=1, ge=1, le=MAX_PAGE)
    pageSize: int = Field(default=MY_TASKS_PAGE_SIZE, ge=1, le=100)


class TaskListItem(BaseModel):
    """`TaskListItem` do contrato; a pessoa vai no campo do bloco, so com o nome (D17)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    status: Literal["todo", "inProgress", "done"]
    reminder: bool
    returned: bool
    dueDate: str | None = None
    dueTime: str | None = None
    overdue: bool
    # `TaskDueGroup` do contrato; ausente na concluida.
    dueGroup: DueGroup | None = None
    completedAt: str | None = None
    version: int
    createdBy: TaskPerson | None = None
    assignee: TaskPerson | None = None
    returnedBy: TaskPerson | None = None


class TaskListCounts(BaseModel):
    """`TaskListCounts` do contrato."""

    model_config = ConfigDict(extra="forbid")

    overdue: int
    today: int
    upcoming: int
    noDueDate: int
    completed: int


class TaskListData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[TaskListItem]
    counts: TaskListCounts
    pagination: Pagination


class TaskListPage(BaseModel):
    """`TaskListPage` do contrato."""

    success: Literal[True] = True
    data: TaskListData

    def to_json(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


def present_my_tasks(view: TaskListPageView) -> TaskListPage:
    return TaskListPage(
        data=TaskListData(
            items=[_list_item(view.box, item) for item in view.items],
            counts=TaskListCounts(
                overdue=view.counts.overdue,
                today=view.counts.today,
                upcoming=view.counts.upcoming,
                noDueDate=view.counts.no_due_date,
                completed=view.counts.completed,
            ),
            pagination=Pagination(
                page=view.page,
                pageSize=view.page_size,
                totalItems=view.total_items,
                totalPages=view.total_pages,
            ),
        )
    )


def _list_item(box: TaskBox, item: TaskListItemView) -> TaskListItem:
    task = item.task
    returned = is_returned(task)
    person = _person(item.person)
    sent = box is TaskBox.SENT
    return TaskListItem(
        id=task.id,
        title=task.title,
        status=_STATUS[task.status],
        reminder=task.reminder,
        returned=returned,
        dueDate=task.due_date.isoformat() if task.due_date else None,
        dueTime=task.due_time.strftime("%H:%M") if task.due_time is not None else None,
        overdue=item.overdue,
        dueGroup=item.due_group,
        completedAt=_timestamp(task.completed_at) if task.completed_at else None,
        version=task.version,
        createdBy=person if box is TaskBox.RECEIVED else None,
        assignee=person if sent and not returned else None,
        returnedBy=person if sent and returned else None,
    )


def _person(person: TaskPersonView | None) -> TaskPerson | None:
    if person is None:
        return None
    return TaskPerson(
        id=person.id,
        name=person.name,
        jobTitleName=person.job_title_name,
        photoUrl=person.photo_url,
    )


# Painel da equipe (SPEC-038, T009)


class TeamPanelQuery(StrictModel):
    """Parametros de `getTeamPanel`: a unidade filtrada, opcional (FR-008)."""

    propertyId: IdentifierStr | None = None
    sectorId: IdentifierStr | None = None


class TeamMemberTasksQuery(StrictModel):
    """Parametros de `listTeamMemberTasks`: os de `listMyTasks`, sem o bloco."""

    section: TaskSection = TaskSection.OPEN
    page: int = Field(default=1, ge=1, le=MAX_PAGE)
    pageSize: int = Field(default=MY_TASKS_PAGE_SIZE, ge=1, le=100)


class TeamAccessData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    isManager: bool


class TeamAccessEnvelope(BaseModel):
    """`TeamAccessEnvelope` do contrato."""

    success: Literal[True] = True
    data: TeamAccessData

    def to_json(self) -> dict[str, Any]:
        return self.model_dump()


class TeamIndicatorsOut(BaseModel):
    """`TeamIndicators` do contrato: `onTimePercent` nulo sem dado, e nao 0 (FR-004)."""

    model_config = ConfigDict(extra="forbid")

    open: int
    overdue: int
    completedLast30Days: int
    onTimePercent: int | None


class TeamUnitOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    propertyId: str
    propertyName: str
    sectorId: str
    sectorName: str


class TeamMemberOut(BaseModel):
    """`TeamMember` do contrato."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    jobTitleName: str | None = None
    propertyName: str
    photoUrl: str | None = None
    openCount: int
    overdueCount: int
    canAssign: bool


class TeamPanelData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    indicators: TeamIndicatorsOut
    units: list[TeamUnitOut]
    members: list[TeamMemberOut]
    generatedAt: str


class TeamPanelEnvelope(BaseModel):
    """`TeamPanelEnvelope` do contrato."""

    success: Literal[True] = True
    data: TeamPanelData

    def to_json(self) -> dict[str, Any]:
        body = self.model_dump(exclude_none=True)
        # `onTimePercent` e `nullable`: o nulo vai na resposta (TAR 38.03).
        body["data"]["indicators"]["onTimePercent"] = self.data.indicators.onTimePercent
        return body


def present_team_access(is_manager: bool) -> TeamAccessEnvelope:
    return TeamAccessEnvelope(data=TeamAccessData(isManager=is_manager))


def present_team_panel(view: TeamPanelView) -> TeamPanelEnvelope:
    indicators = view.indicators
    return TeamPanelEnvelope(
        data=TeamPanelData(
            indicators=TeamIndicatorsOut(
                open=indicators.open,
                overdue=indicators.overdue,
                completedLast30Days=indicators.completed_last_30_days,
                onTimePercent=indicators.on_time_percent,
            ),
            units=[
                TeamUnitOut(
                    propertyId=unit.property_id,
                    propertyName=unit.property_name,
                    sectorId=unit.sector_id,
                    sectorName=unit.sector_name,
                )
                for unit in view.units
            ],
            members=[
                TeamMemberOut(
                    id=member.id,
                    name=member.name,
                    jobTitleName=member.job_title_name,
                    propertyName=member.property_name,
                    photoUrl=member.photo_url,
                    openCount=member.open_count,
                    overdueCount=member.overdue_count,
                    canAssign=member.can_assign,
                )
                for member in view.members
            ],
            generatedAt=_timestamp(view.generated_at),
        )
    )


# `getTaskSummary` (SPEC-030, T073): so o que o Chat precisa para o aviso.


def present_task_summary(task: DomainTask) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": task.id,
        "title": task.title,
        "createdById": task.created_by,
        "createdAt": _timestamp(task.created_at),
    }
    if task.source is not None:
        data["source"] = {
            "type": "chatMessage",
            "conversationId": task.source.conversation_id,
            "messageId": task.source.message_id,
        }
    return {"success": True, "data": data}


# `searchTasks` e `listSearchAssignees` (SPEC-039, T012 e T027)

SEARCH_PAGE_SIZE = 50
SEARCH_STATUS_MAX_ITEMS = 4
SearchText = Annotated[str, StringConstraints(min_length=2, max_length=100)]


class SearchTasksQuery(StrictModel):
    """Parametros de `searchTasks`. `status` chega como lista (`explode: true`).

    As regras que ligam um parametro a outro ficam em `to_filters`: sem `q` e sem filtro,
    `due` junto com o periodo e `dueTo` antes de `dueFrom` sao recusados.
    """

    q: SearchText | None = None
    scope: SearchScope = SearchScope.MINE
    status: Annotated[list[SearchStatus], Field(max_length=SEARCH_STATUS_MAX_ITEMS)] | None = None
    assigneeId: IdentifierStr | None = None
    due: SearchDue | None = None
    dueFrom: DueDate | None = None
    dueTo: DueDate | None = None
    page: int = Field(default=1, ge=1, le=MAX_PAGE)
    pageSize: int = Field(default=SEARCH_PAGE_SIZE, ge=1, le=100)

    def to_filters(self) -> SearchFilters:
        statuses = self.status or []
        if len(set(statuses)) != len(statuses):
            # `uniqueItems: true` do contrato.
            raise InvalidFieldError("status", REASON_INVALID_FORMAT)
        if self.due is not None and (self.dueFrom is not None or self.dueTo is not None):
            raise InvalidFieldError("due", REASON_INVALID_FORMAT)
        if self.dueFrom is not None and self.dueTo is not None and self.dueTo < self.dueFrom:
            raise InvalidFieldError("dueTo", REASON_INVALID_FORMAT)
        filters = SearchFilters(
            terms=search_terms(self.q) if self.q is not None else None,
            statuses=frozenset(statuses),
            assignee_id=self.assigneeId,
            due=self.due,
            due_from=self.dueFrom,
            due_to=self.dueTo,
        )
        if filters == SearchFilters():
            # Sem texto, a busca precisa de ao menos um filtro (cenario 3.6).
            raise InvalidFieldError("q", REASON_REQUIRED)
        return filters


class SearchAssigneesQuery(StrictModel):
    """Parametros de `listSearchAssignees`."""

    scope: SearchScope = SearchScope.MINE
    search: SearchText | None = None
    page: int = Field(default=1, ge=1, le=MAX_PAGE)
    pageSize: int = Field(default=SEARCH_PAGE_SIZE, ge=1, le=100)


class TaskSearchItem(BaseModel):
    """`TaskSearchItem` do contrato: o bloco e as duas pessoas, com nome e foto (D8)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    status: Literal["todo", "inProgress", "done"]
    reminder: bool
    returned: bool
    dueDate: str | None = None
    dueTime: str | None = None
    overdue: bool
    completedAt: str | None = None
    version: int
    box: SearchBox
    createdBy: TaskPerson | None = None
    assignee: TaskPerson | None = None


class TaskSearchData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[TaskSearchItem]
    pagination: Pagination


class TaskSearchPage(BaseModel):
    """`TaskSearchPage` do contrato."""

    success: Literal[True] = True
    data: TaskSearchData

    def to_json(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


def present_task_search(view: TaskSearchPageView) -> TaskSearchPage:
    return TaskSearchPage(
        data=TaskSearchData(
            items=[_search_item(item) for item in view.items],
            pagination=Pagination(
                page=view.page,
                pageSize=view.page_size,
                totalItems=view.total_items,
                totalPages=view.total_pages,
            ),
        )
    )


def _search_item(item: TaskSearchItemView) -> TaskSearchItem:
    task = item.task
    return TaskSearchItem(
        id=task.id,
        title=task.title,
        status=_STATUS[task.status],
        reminder=task.reminder,
        returned=is_returned(task),
        dueDate=task.due_date.isoformat() if task.due_date else None,
        dueTime=task.due_time.strftime("%H:%M") if task.due_time is not None else None,
        overdue=item.overdue,
        completedAt=_timestamp(task.completed_at) if task.completed_at else None,
        version=task.version,
        box=item.box,
        createdBy=_person(item.created_by),
        assignee=_person(item.assignee),
    )
