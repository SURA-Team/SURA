"""Entradas e saidas de Tarefas, em camelCase (ADR-010), iguais as do contrato (T039).

Campo desconhecido e `null` explicito sao recusados (`additionalProperties: false` e
campos sem `nullable` no contrato). Os campos opcionais ausentes nao vao na resposta.
O titulo e conferido pelo dominio, que retira os espacos das pontas antes de medir.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from tasks_api.api.validation import StrictModel
from tasks_api.application.list_assignee_options import AssigneeOptionPageView
from tasks_api.domain.task import (
    DESCRIPTION_MAX_LENGTH,
    SourceType,
    TaskSource,
    TaskStatus,
    is_overdue,
    is_returned,
)
from tasks_api.domain.task import Task as DomainTask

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


def present_task(task: DomainTask, *, now: datetime, time_zone: str) -> TaskEnvelope:
    """Monta a resposta da tarefa, com o atraso no fuso de `TASKS_TIME_ZONE` (D7)."""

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
            returnInfo=_return_info(task),
            createdById=task.created_by,
            assigneeId=task.assignee_id,
            dueDate=task.due_date.isoformat() if task.due_date else None,
            dueTime=task.due_time.strftime("%H:%M") if task.due_time else None,
            overdue=is_overdue(task, now, time_zone),
            source=source,
            createdAt=_timestamp(task.created_at),
            completedAt=_timestamp(task.completed_at) if task.completed_at else None,
            version=task.version,
        )
    )


def _return_info(task: DomainTask) -> TaskReturnInfo | None:
    if not is_returned(task):
        return None
    # As restricoes do banco garantem os tres dados na tarefa sem responsavel.
    assert task.returned_by is not None
    assert task.returned_at is not None
    assert task.return_reason is not None
    return TaskReturnInfo(
        returnedById=task.returned_by,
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
