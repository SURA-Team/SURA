"""Repositorio PostgreSQL de `tasks` (data-model.md da SPEC-035 e da SPEC-036)."""

from __future__ import annotations

import uuid
from dataclasses import replace

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from tasks_api.application.errors import PreconditionFailedError, TaskNotFoundError
from tasks_api.application.ports.repositories import DuplicateIdempotencyKeyError
from tasks_api.domain.task import SourceType, Task, TaskSource, TaskStatus
from tasks_api.infrastructure.database.models import TaskModel

IDEMPOTENCY_CONSTRAINT = "uq_tasks_created_by_idempotency"
# O que as alteracoes da pessoa mudam; o resto da linha e da criacao.
EDITABLE_COLUMNS = (
    "title",
    "description",
    "status",
    "assignee_id",
    "assignee_property_id",
    "assignee_sector_id",
    "created_by_property_id",
    "created_by_sector_id",
    "due_date",
    "due_time",
    "updated_at",
    "completed_at",
    "deleted_at",
    "deletion_reason",
    "version",
    "returned_by",
    "returned_at",
    "return_reason",
)


class PostgresTaskRepository:
    """Grava e le as tarefas na sessao recebida, na transacao de quem orquestra."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, task: Task) -> None:
        """Grava a tarefa; a chave repetida do mesmo criador nao derruba a transacao (D8).

        `ON CONFLICT DO NOTHING` espera o pedido concorrente com a mesma chave terminar:
        se ele gravou, nada e inserido aqui e quem chama le a tarefa dele.
        """

        inserted = self._session.execute(
            insert(TaskModel)
            .values(**_to_row(task))
            .on_conflict_do_nothing(constraint=IDEMPOTENCY_CONSTRAINT)
            .returning(TaskModel.id)
        ).scalar_one_or_none()
        if inserted is None:
            raise DuplicateIdempotencyKeyError

    def get(self, task_id: str) -> Task | None:
        try:
            key = uuid.UUID(task_id)
        except ValueError:
            return None
        row = self._session.get(TaskModel, key)
        return _to_task(row) if row is not None else None

    def get_by_idempotency_key(self, created_by: str, idempotency_key: str) -> Task | None:
        row = self._session.execute(
            select(TaskModel).where(
                TaskModel.created_by == created_by,
                TaskModel.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return _to_task(row) if row is not None else None

    def list_open(self) -> list[Task]:
        """Pelo indice parcial das abertas; na ordem de criacao, para a passagem ser estavel."""

        rows = self._session.execute(
            select(TaskModel)
            .where(TaskModel.status != TaskStatus.DONE.value, TaskModel.deleted_at.is_(None))
            .order_by(TaskModel.created_at, TaskModel.id)
        ).scalars()
        return [_to_task(row) for row in rows]

    def get_for_update(self, task_id: str) -> Task | None:
        try:
            key = uuid.UUID(task_id)
        except ValueError:
            return None
        row = self._session.execute(
            select(TaskModel).where(TaskModel.id == key).with_for_update()
        ).scalar_one_or_none()
        return _to_task(row) if row is not None else None

    def update(self, task: Task) -> None:
        self._session.execute(
            update(TaskModel)
            .where(TaskModel.id == uuid.UUID(task.id))
            .values(
                assignee_id=task.assignee_id,
                assignee_property_id=task.assignee_property_id,
                assignee_sector_id=task.assignee_sector_id,
                created_by_property_id=task.created_by_property_id,
                created_by_sector_id=task.created_by_sector_id,
                deleted_at=task.deleted_at,
                deletion_reason=task.deletion_reason,
                updated_at=task.updated_at,
                version=task.version,
            )
        )

    def save_if_version(self, task: Task, expected_version: int) -> Task:
        """`UPDATE ... WHERE version = :esperada` (SPEC-036, D4).

        O pedido concorrente espera a linha travada e ja encontra a versao seguinte: so um
        dos dois grava.
        """

        # A tarefa foi montada sobre outra versao: gravar apagaria a mudanca do meio.
        if task.version != expected_version:
            raise PreconditionFailedError

        saved = replace(task, version=expected_version + 1)
        key = uuid.UUID(task.id)
        updated = self._session.execute(
            update(TaskModel)
            .where(TaskModel.id == key, TaskModel.version == expected_version)
            .values(**{column: _to_row(saved)[column] for column in EDITABLE_COLUMNS})
            .returning(TaskModel.id)
        ).scalar_one_or_none()
        if updated is None:
            exists = self._session.execute(
                select(TaskModel.id).where(TaskModel.id == key)
            ).scalar_one_or_none()
            raise TaskNotFoundError if exists is None else PreconditionFailedError
        return saved


def _to_row(task: Task) -> dict[str, object]:
    return {
        "id": uuid.UUID(task.id),
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "created_by": task.created_by,
        "assignee_id": task.assignee_id,
        "assignee_property_id": task.assignee_property_id,
        "assignee_sector_id": task.assignee_sector_id,
        "created_by_property_id": task.created_by_property_id,
        "created_by_sector_id": task.created_by_sector_id,
        "due_date": task.due_date,
        "due_time": task.due_time,
        "source_type": task.source.type.value if task.source else None,
        "source_conversation_id": task.source.conversation_id if task.source else None,
        "source_message_id": task.source.message_id if task.source else None,
        "idempotency_key": task.idempotency_key,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "completed_at": task.completed_at,
        "deleted_at": task.deleted_at,
        "deletion_reason": task.deletion_reason,
        "version": task.version,
        "returned_by": task.returned_by,
        "returned_at": task.returned_at,
        "return_reason": task.return_reason,
    }


def _to_task(row: TaskModel) -> Task:
    source = None
    if row.source_type is not None:
        assert row.source_conversation_id is not None and row.source_message_id is not None
        source = TaskSource(
            type=SourceType(row.source_type),
            conversation_id=row.source_conversation_id,
            message_id=row.source_message_id,
        )
    return Task(
        id=str(row.id),
        title=row.title,
        description=row.description,
        status=TaskStatus(row.status),
        created_by=row.created_by,
        assignee_id=row.assignee_id,
        assignee_property_id=row.assignee_property_id,
        assignee_sector_id=row.assignee_sector_id,
        created_by_property_id=row.created_by_property_id,
        created_by_sector_id=row.created_by_sector_id,
        due_date=row.due_date,
        due_time=row.due_time,
        source=source,
        idempotency_key=row.idempotency_key,
        created_at=row.created_at,
        updated_at=row.updated_at,
        completed_at=row.completed_at,
        deleted_at=row.deleted_at,
        deletion_reason=row.deletion_reason,
        version=row.version,
        returned_by=row.returned_by,
        returned_at=row.returned_at,
        return_reason=row.return_reason,
    )
