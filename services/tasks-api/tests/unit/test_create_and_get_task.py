"""Casos de uso `CreateTask` e `GetTask` com repositorios em memoria (T036 a T038).

A atribuicao a colega fica em `test_create_task.py` (T058).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, time

import pytest
from memory_uow import MemoryUnitOfWork
from stubs import FakeJobTitles, FakePhotoUrls, FakeUsers

from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.application.errors import TaskNotFoundError
from tasks_api.application.get_task import GetTask
from tasks_api.application.task_people import TaskPeople, TaskPersonView
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.history import HistoryAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import InvalidTaskFieldError
from tasks_api.infrastructure.audit import InMemoryAuditTrail

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


def _principal(user_id: str = "u-1") -> Principal:
    return Principal(user_id=user_id, permissions=())


def _get_task(
    uow: MemoryUnitOfWork, audit: InMemoryAuditTrail, users: FakeUsers | None = None
) -> GetTask:
    return GetTask(
        uow, audit, TaskPeople(users or FakeUsers(), FakePhotoUrls(), FakeJobTitles())
    )


def _command(**changes: object) -> CreateTaskCommand:
    base = CreateTaskCommand(title="Conferir o cofre", idempotency_key="chave-1")
    return replace(base, **changes)


@pytest.fixture
def uow() -> MemoryUnitOfWork:
    return MemoryUnitOfWork()


@pytest.fixture
def audit() -> InMemoryAuditTrail:
    return InMemoryAuditTrail()


@pytest.fixture
def create(uow: MemoryUnitOfWork, audit: InMemoryAuditTrail) -> CreateTask:
    return CreateTask(uow, audit, FakeUsers(), now=lambda: NOW, new_id=lambda: "t-1")


def test_cria_o_lembrete_com_historico_e_auditoria(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail
) -> None:
    result = create(
        _principal(),
        _command(due_date=date(2026, 12, 9), due_time=time(13, 0)),
        correlation_id="c-1",
    )

    assert result.created is True
    task = result.task
    assert (task.id, task.created_by, task.assignee_id) == ("t-1", "u-1", "u-1")
    assert task.reminder is True
    assert (task.due_date, task.due_time) == (date(2026, 12, 9), time(13, 0))
    assert task.created_at == NOW
    assert [entry.action for entry in uow.history.entries] == [HistoryAction.CREATED]
    assert uow.history.entries[0].correlation_id == "c-1"
    assert [event.action for event in audit.list_events()] == [AuditAction.TASK_CREATED]


def test_responsavel_igual_a_quem_cria_e_lembrete(create: CreateTask) -> None:
    result = create(_principal(), _command(assignee_id="u-1"), correlation_id=None)

    assert result.task.reminder is True


def test_titulo_invalido_nao_grava_nada(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail
) -> None:
    with pytest.raises(InvalidTaskFieldError):
        create(_principal(), _command(title="   "), correlation_id=None)

    assert uow.tasks.rows == {} and audit.list_events() == []


def test_repetido_devolve_a_tarefa_sem_historico_nem_auditoria(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail
) -> None:
    first = create(_principal(), _command(), correlation_id=None)

    again = create(_principal(), _command(title="   "), correlation_id=None)

    assert again.created is False
    assert again.task == first.task
    assert len(uow.history.entries) == 1
    assert len(audit.list_events()) == 1


def test_pedido_concorrente_devolve_a_tarefa_do_primeiro(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail
) -> None:
    winner = replace(
        create(_principal(), _command(), correlation_id=None).task, id="t-0"
    )
    uow.tasks.rows.clear()
    uow.history.entries.clear()
    uow.tasks.concurrent = winner
    audit_before = len(audit.list_events())

    result = create(_principal(), _command(), correlation_id=None)

    assert result.created is False
    assert result.task == winner
    assert uow.history.entries == []
    assert len(audit.list_events()) == audit_before


def test_get_task_devolve_a_quem_criou_e_ao_responsavel(uow: MemoryUnitOfWork) -> None:
    audit = InMemoryAuditTrail()
    task = CreateTask(uow, audit, FakeUsers(), now=lambda: NOW, new_id=lambda: "t-1")(
        _principal(), _command(), correlation_id=None
    ).task
    uow.tasks.rows["t-1"] = replace(task, assignee_id="u-2")
    get = _get_task(uow, audit)

    for viewer in ("u-1", "u-2"):
        view = get(_principal(viewer), "t-1", access_token=None, correlation_id=None)
        assert (view.task.id, view.people) == ("t-1", {})


def test_get_task_traz_as_pessoas_da_tarefa(uow: MemoryUnitOfWork) -> None:
    # SPEC-036, T046: quem criou, quem devolveu e, sem responsavel, mais ninguem.
    audit, users = InMemoryAuditTrail(), FakeUsers()
    users.put("u-1", name="Ana Souza", photo_file_id="f-1", job_title_id="c-1")
    users.put("u-2", "inactive", name="Bruno Lima")
    task = CreateTask(uow, audit, users, now=lambda: NOW, new_id=lambda: "t-1")(
        _principal(), _command(), correlation_id=None
    ).task
    uow.tasks.rows["t-1"] = replace(
        task, assignee_id=None, returned_by="u-2", returned_at=NOW, return_reason="Folga"
    )

    view = _get_task(uow, audit, users)(
        _principal(), "t-1", access_token="tok", correlation_id=None
    )

    assert users.lookups == [["u-1", "u-2"]]
    assert view.people == {
        "u-1": TaskPersonView(
            "u-1", "Ana Souza", "https://arquivos.local/f-1?assinatura=x", "Cargo c-1"
        ),
        "u-2": TaskPersonView("u-2", "Bruno Lima"),
    }


def test_get_task_recusa_os_demais_com_auditoria(uow: MemoryUnitOfWork) -> None:
    audit = InMemoryAuditTrail()
    CreateTask(uow, audit, FakeUsers(), now=lambda: NOW, new_id=lambda: "t-1")(
        _principal(), _command(), correlation_id=None
    )
    get = _get_task(uow, audit)

    with pytest.raises(TaskNotFoundError):
        get(_principal("u-3"), "t-1", access_token=None, correlation_id="c-9")

    denied = audit.list_events()[-1]
    assert denied.action is AuditAction.TASK_ACCESS_DENIED
    assert (denied.resource_id, denied.user_id, denied.correlation_id) == ("t-1", "u-3", "c-9")
    assert denied.success is False


def test_get_task_inexistente_ou_excluida_nao_audita(uow: MemoryUnitOfWork) -> None:
    audit = InMemoryAuditTrail()
    task = CreateTask(uow, audit, FakeUsers(), now=lambda: NOW, new_id=lambda: "t-1")(
        _principal(), _command(), correlation_id=None
    ).task
    uow.tasks.rows["t-1"] = replace(task, deleted_at=NOW)
    events_before = len(audit.list_events())
    get = _get_task(uow, audit)

    for task_id in ("t-1", "t-404"):
        with pytest.raises(TaskNotFoundError):
            get(_principal("u-1"), task_id, access_token=None, correlation_id=None)

    assert len(audit.list_events()) == events_before
