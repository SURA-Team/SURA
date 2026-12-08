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
    StringConstraints,
    field_validator,
)

from tasks_api.api.validation import StrictModel
from tasks_api.domain.task import (
    DESCRIPTION_MAX_LENGTH,
    SourceType,
    TaskSource,
    TaskStatus,
    is_overdue,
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


class Task(BaseModel):
    """`Task` do contrato; `reminder` e `overdue` sao calculados na leitura (D6 e D7)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    description: str | None = None
    status: Literal["todo", "inProgress", "done"]
    reminder: bool
    createdById: str
    assigneeId: str
    dueDate: str | None = None
    dueTime: str | None = None
    overdue: bool
    source: TaskSourceOutput | None = None
    createdAt: str
    completedAt: str | None = None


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
            createdById=task.created_by,
            assigneeId=task.assignee_id,
            dueDate=task.due_date.isoformat() if task.due_date else None,
            dueTime=task.due_time.strftime("%H:%M") if task.due_time else None,
            overdue=is_overdue(task, now, time_zone),
            source=source,
            createdAt=_timestamp(task.created_at),
            completedAt=_timestamp(task.completed_at) if task.completed_at else None,
        )
    )


_STATUS: dict[TaskStatus, Literal["todo", "inProgress", "done"]] = {
    TaskStatus.TODO: "todo",
    TaskStatus.IN_PROGRESS: "inProgress",
    TaskStatus.DONE: "done",
}


def _timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
