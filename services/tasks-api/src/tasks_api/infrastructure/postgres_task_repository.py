"""Repositorio PostgreSQL de `tasks` (data-model.md da SPEC-035 e da SPEC-036)."""

from __future__ import annotations

import uuid
from collections.abc import Collection, Sequence
from dataclasses import replace
from datetime import date, datetime, time

from sqlalchemy import ColumnElement, and_, case, func, or_, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from tasks_api.application.errors import PreconditionFailedError, TaskNotFoundError
from tasks_api.application.ports.repositories import DuplicateIdempotencyKeyError
from tasks_api.domain.my_tasks import BoxCounts, TaskBox, TaskSection
from tasks_api.domain.task import SourceType, Task, TaskSource, TaskStatus
from tasks_api.infrastructure.database.models import TaskModel

# Tarefas que ainda podem ter aviso de prazo (SPEC-037, D4), o mesmo filtro do indice
# parcial `ix_tasks_deadline_notice`.
DEADLINE_CANDIDATE_FILTER = (
    TaskModel.status != "done",
    TaskModel.deleted_at.is_(None),
    TaskModel.assignee_id.is_not(None),
    TaskModel.due_date.is_not(None),
    TaskModel.deadline_notice_stage < 3,
)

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

    def get_many(self, task_ids: Collection[str]) -> dict[str, Task]:
        if not task_ids:
            return {}
        rows = self._session.execute(
            select(TaskModel).where(TaskModel.id.in_([uuid.UUID(task_id) for task_id in task_ids]))
        ).scalars()
        return {task.id: task for task in map(_to_task, rows)}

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
                returned_by=task.returned_by,
                returned_at=task.returned_at,
                return_reason=task.return_reason,
                **_notice_values(task),
            )
        )

    def claim_deadline_candidates(
        self, due_until: date, after: tuple[date, str] | None, limit: int
    ) -> list[Task]:
        """Candidatas ao aviso de prazo, com a linha reservada ate o fim da transacao.

        Pelo indice parcial, na ordem do prazo e do identificador; `after` continua da
        ultima candidata da pagina anterior. `SKIP LOCKED`: a tarefa que uma pessoa esta
        alterando fica para a passagem seguinte, sem esperar (D4).
        """

        query = select(TaskModel).where(*DEADLINE_CANDIDATE_FILTER, TaskModel.due_date <= due_until)
        if after is not None:
            query = query.where(
                tuple_(TaskModel.due_date, TaskModel.id) > tuple_(after[0], uuid.UUID(after[1]))
            )
        rows = self._session.execute(
            query.order_by(TaskModel.due_date, TaskModel.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        ).scalars()
        return [_to_task(row) for row in rows]

    def set_deadline_notice_stage(self, task_id: str, stage: int) -> None:
        """Grava a etapa tratada, sem somar a `version` (SPEC-037, D7)."""

        self._session.execute(
            update(TaskModel)
            .where(TaskModel.id == uuid.UUID(task_id))
            .values(deadline_notice_stage=int(stage))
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
            .values(
                **{column: _to_row(saved)[column] for column in EDITABLE_COLUMNS},
                **_notice_values(saved),
            )
            .returning(TaskModel.id)
        ).scalar_one_or_none()
        if updated is None:
            exists = self._session.execute(
                select(TaskModel.id).where(TaskModel.id == key)
            ).scalar_one_or_none()
            raise TaskNotFoundError if exists is None else PreconditionFailedError
        return saved

    def list_by_box(
        self,
        actor_id: str,
        box: TaskBox,
        section: TaskSection,
        *,
        today: date,
        now_time: time,
        completed_since: datetime,
        page: int,
        page_size: int,
    ) -> list[Task]:
        query = select(TaskModel).where(_in_box(actor_id, box), TaskModel.deleted_at.is_(None))
        if section is TaskSection.COMPLETED:
            query = query.where(_recently_completed(completed_since)).order_by(
                TaskModel.completed_at.desc(), TaskModel.id
            )
        else:
            # Sem hora, o prazo conta como o fim do dia (FR-003); o `id` so desempata, para
            # nenhum item se repetir nem faltar entre as paginas.
            query = query.where(_is_open()).order_by(
                _due_group(today, now_time),
                TaskModel.due_date,
                TaskModel.due_time.nulls_last(),
                TaskModel.created_at,
                TaskModel.id,
            )
        rows = self._session.execute(
            query.limit(page_size).offset((page - 1) * page_size)
        ).scalars()
        return [_to_task(row) for row in rows]

    def count_by_box(
        self,
        actor_id: str,
        box: TaskBox,
        *,
        today: date,
        now_time: time,
        completed_since: datetime,
    ) -> BoxCounts:
        group = _due_group(today, now_time)
        completed = _recently_completed(completed_since)
        row = self._session.execute(
            select(
                *(
                    func.count().filter(_is_open(), group == number)
                    for number in (_OVERDUE, _TODAY, _UPCOMING, _NO_DUE_DATE)
                ),
                func.count().filter(completed),
            ).where(
                _in_box(actor_id, box),
                TaskModel.deleted_at.is_(None),
                or_(_is_open(), completed),
            )
        ).one()
        return BoxCounts(*row)


    def team_open_counts(
        self, member_ids: Sequence[str], *, today: date, now_time: time
    ) -> dict[str, tuple[int, int]]:
        """Abertas e atrasadas de cada pessoa da equipe (SPEC-038, D4).

        So as tarefas atribuidas a pessoa por outra, sem as excluidas: o lembrete e a
        devolvida ficam de fora por construcao. Pelo indice `ix_tasks_open_assignee`.
        """

        if not member_ids:
            return {}
        rows = self._session.execute(
            select(
                TaskModel.assignee_id,
                func.count(),
                func.count().filter(_due_group(today, now_time) == _OVERDUE),
            )
            .where(_assigned_to_team(member_ids), _is_open())
            .group_by(TaskModel.assignee_id)
        ).all()
        return {assignee_id: (opened, overdue) for assignee_id, opened, overdue in rows}

    def team_completed_since(
        self, member_ids: Sequence[str], since: datetime
    ) -> list[tuple[date | None, time | None, datetime]]:
        """Prazo e conclusao das concluidas da equipe desde `since`, para os indicadores de
        conclusao (SPEC-038, D4). Pelo indice `ix_tasks_done_assignee`."""

        if not member_ids:
            return []
        rows = self._session.execute(
            select(TaskModel.due_date, TaskModel.due_time, TaskModel.completed_at).where(
                _assigned_to_team(member_ids), _recently_completed(since)
            )
        ).all()
        return [(due_date, due_time, completed_at) for due_date, due_time, completed_at in rows]


def _assigned_to_team(member_ids: Sequence[str]) -> ColumnElement[bool]:
    """Atribuida a alguem da equipe por outra pessoa, e nao excluida (data-model.md)."""

    return and_(
        TaskModel.assignee_id.in_(list(member_ids)),
        TaskModel.created_by != TaskModel.assignee_id,
        TaskModel.deleted_at.is_(None),
    )


# Grupos da aberta como numero, na ordem em que aparecem (SPEC-036, D11).
_OVERDUE, _TODAY, _UPCOMING, _NO_DUE_DATE = range(4)


def _in_box(actor_id: str, box: TaskBox) -> ColumnElement[bool]:
    """O filtro de cada bloco (data-model.md da SPEC-036, "Derivados")."""

    if box is TaskBox.REMINDERS:
        return and_(TaskModel.created_by == actor_id, TaskModel.assignee_id == actor_id)
    if box is TaskBox.RECEIVED:
        return and_(TaskModel.assignee_id == actor_id, TaskModel.created_by != actor_id)
    # Enviadas: a devolvida, sem responsavel, tambem entra.
    return and_(
        TaskModel.created_by == actor_id,
        or_(TaskModel.assignee_id.is_(None), TaskModel.assignee_id != actor_id),
    )


def _is_open() -> ColumnElement[bool]:
    return TaskModel.status != TaskStatus.DONE.value


def _recently_completed(since: datetime) -> ColumnElement[bool]:
    return and_(TaskModel.status == TaskStatus.DONE.value, TaskModel.completed_at >= since)


def _due_group(today: date, now_time: time) -> ColumnElement[int]:
    """A regra de `due_group` do dominio em SQL, para a pagina e as contagens concordarem."""

    return case(
        (TaskModel.due_date.is_(None), _NO_DUE_DATE),
        (TaskModel.due_date < today, _OVERDUE),
        (TaskModel.due_date > today, _UPCOMING),
        # Hoje: sem hora, vence no fim do dia; com hora, a partir do minuto seguinte.
        (TaskModel.due_time < now_time, _OVERDUE),
        else_=_TODAY,
    )


def _notice_values(task: Task) -> dict[str, object]:
    """Ancora e etapa dos avisos de prazo numa alteracao (SPEC-037, D5 e D7).

    A ancora nova (prazo, reabertura ou responsavel) zera a etapa. Com a mesma ancora, a
    etapa fica a do banco: a rotina de prazo pode te-la avancado depois da leitura de quem
    altera, e a alteracao nao a pode voltar.
    """

    anchor = task.notice_anchor_at or task.updated_at
    return {
        "notice_anchor_at": anchor,
        "deadline_notice_stage": case(
            (TaskModel.notice_anchor_at == anchor, TaskModel.deadline_notice_stage),
            else_=int(task.deadline_notice_stage),
        ),
    }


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
        "notice_anchor_at": task.notice_anchor_at or task.created_at,
        "deadline_notice_stage": int(task.deadline_notice_stage),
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
        notice_anchor_at=row.notice_anchor_at,
        deadline_notice_stage=row.deadline_notice_stage,
    )
