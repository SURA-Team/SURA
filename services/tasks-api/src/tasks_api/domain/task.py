"""Tarefa e as regras puras da criacao (SPEC-035; data-model.md, tabela `tasks`).

O lembrete e a tarefa em que quem cria e o responsavel (D6): nao ha coluna de tipo. O
prazo e data com hora opcional, no horario local, e o atraso e calculado na leitura no
fuso `TASKS_TIME_ZONE` (D7).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from enum import StrEnum
from zoneinfo import ZoneInfo

TITLE_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 4000


class TaskStatus(StrEnum):
    """Status do modulo, com os valores do contrato (FR-003)."""

    TODO = "todo"
    IN_PROGRESS = "inProgress"
    DONE = "done"


class SourceType(StrEnum):
    """Origem da tarefa (D9): por enquanto, so a mensagem do Chat."""

    CHAT_MESSAGE = "chatMessage"


# Motivos de `details.reason` no contrato (`ValidationError`).
REASON_REQUIRED = "required"
REASON_INVALID_FORMAT = "invalid_format"
REASON_DUE_TIME_WITHOUT_DATE = "due_time_without_date"
# Responsavel inexistente, inativo ou de outra propriedade, sem distinguir os casos (D5).
REASON_ASSIGNEE_NOT_ELIGIBLE = "assignee_not_eligible"


class InvalidTaskFieldError(ValueError):
    """Campo da tarefa recusado; o 400 informa o campo e o motivo, nunca o valor (ADR-011)."""

    def __init__(self, field: str, reason: str) -> None:
        super().__init__(f"Campo invalido: {field} ({reason})")
        self.field = field
        self.reason = reason


@dataclass(frozen=True, slots=True)
class TaskSource:
    """Referencia a mensagem de origem: so identificadores, sem texto da conversa (D9)."""

    type: SourceType
    conversation_id: str
    message_id: str


@dataclass(frozen=True, slots=True)
class Task:
    """Tarefa como gravada em `tasks`."""

    id: str
    title: str
    status: TaskStatus
    created_by: str
    assignee_id: str
    idempotency_key: str
    created_at: datetime
    updated_at: datetime
    description: str | None = None
    due_date: date | None = None
    due_time: time | None = None
    source: TaskSource | None = None
    assignee_property_id: str | None = None
    assignee_sector_id: str | None = None
    created_by_property_id: str | None = None
    created_by_sector_id: str | None = None
    completed_at: datetime | None = None
    deleted_at: datetime | None = None
    deletion_reason: str | None = None

    @property
    def reminder(self) -> bool:
        return is_reminder(self.created_by, self.assignee_id)


def normalize_title(title: str) -> str:
    """Titulo de uma linha, sem os espacos das pontas (FR-001 e FR-002).

    Recusa quebra de linha em qualquer posicao, vazio, so espacos e acima do limite.
    """

    if "".join(title.splitlines()) != title:
        raise InvalidTaskFieldError("title", REASON_INVALID_FORMAT)
    normalized = title.strip()
    if not normalized:
        raise InvalidTaskFieldError("title", REASON_REQUIRED)
    if len(normalized) > TITLE_MAX_LENGTH:
        raise InvalidTaskFieldError("title", REASON_INVALID_FORMAT)
    return normalized


def normalize_description(description: str | None) -> str | None:
    """Descricao vazia vira nula; acima do limite e recusada."""

    if description is None or description == "":
        return None
    if len(description) > DESCRIPTION_MAX_LENGTH:
        raise InvalidTaskFieldError("description", REASON_INVALID_FORMAT)
    return description


def validate_due(due_date: date | None, due_time: time | None) -> time | None:
    """Hora so com data; devolve a hora sem segundos (data-model.md, `tasks.due_time`)."""

    if due_time is None:
        return None
    if due_date is None:
        raise InvalidTaskFieldError("dueTime", REASON_DUE_TIME_WITHOUT_DATE)
    return due_time.replace(second=0, microsecond=0, tzinfo=None)


def is_reminder(created_by: str, assignee_id: str) -> bool:
    """Lembrete: quem cria e o responsavel (D6)."""

    return created_by == assignee_id


def is_overdue(task: Task, now: datetime, time_zone: str) -> bool:
    """Atraso no fuso informado (D7).

    Sem hora, a tarefa fica atrasada a partir do dia seguinte ao prazo; com hora, a
    partir do minuto seguinte. A concluida nunca esta atrasada.
    """

    if task.status is TaskStatus.DONE or task.due_date is None:
        return False
    local_now = now.astimezone(ZoneInfo(time_zone))
    if task.due_time is None:
        return local_now.date() > task.due_date
    current_minute = local_now.replace(second=0, microsecond=0, tzinfo=None)
    return current_minute > datetime.combine(task.due_date, task.due_time)


def new_task(
    *,
    task_id: str,
    title: str,
    created_by: str,
    idempotency_key: str,
    now: datetime,
    description: str | None = None,
    assignee_id: str | None = None,
    due_date: date | None = None,
    due_time: time | None = None,
    source: TaskSource | None = None,
) -> Task:
    """Monta a tarefa nova com as regras puras: toda tarefa nasce `todo` (FR-003).

    Sem responsavel, o responsavel e quem cria (FR-004). A validacao do colega (mesma
    propriedade, ativo) depende de Usuarios e fica na aplicacao (D5).
    """

    return Task(
        id=task_id,
        title=normalize_title(title),
        description=normalize_description(description),
        status=TaskStatus.TODO,
        created_by=created_by,
        assignee_id=assignee_id or created_by,
        due_date=due_date,
        due_time=validate_due(due_date, due_time),
        source=source,
        idempotency_key=idempotency_key,
        created_at=now,
        updated_at=now,
    )
