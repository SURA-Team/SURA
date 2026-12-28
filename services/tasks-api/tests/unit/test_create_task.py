"""Atribuicao a colega em `CreateTask` (SPEC-035, T058; D5 e DEC-035)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from memory_uow import MemoryUnitOfWork
from stubs import FakeUsers

from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.application.errors import DependencyUnavailableError, InvalidFieldError
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import InvalidTaskFieldError
from tasks_api.infrastructure.audit import InMemoryAuditTrail

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


def _command(**changes: object) -> CreateTaskCommand:
    base = CreateTaskCommand(title="Repor toalhas", idempotency_key="chave-1")
    return replace(base, **changes)


@pytest.fixture
def uow() -> MemoryUnitOfWork:
    return MemoryUnitOfWork()


@pytest.fixture
def audit() -> InMemoryAuditTrail:
    return InMemoryAuditTrail()


@pytest.fixture
def users() -> FakeUsers:
    fake = FakeUsers()
    fake.put("u-1", property_id="p-1", sector_id="s-recepcao")
    fake.put("u-2", property_id="p-1", sector_id="s-governanca")
    fake.put("u-outra", property_id="p-2", sector_id="s-1")
    fake.put("u-inativo", status="inactive", property_id="p-1", sector_id="s-1")
    fake.put("u-sem-vinculo")
    return fake


@pytest.fixture
def create(uow: MemoryUnitOfWork, audit: InMemoryAuditTrail, users: FakeUsers) -> CreateTask:
    return CreateTask(uow, audit, users, now=lambda: NOW, new_id=lambda: "t-1")


def _principal(user_id: str = "u-1") -> Principal:
    return Principal(user_id=user_id, permissions=())


def test_colega_da_mesma_propriedade_recebe_a_tarefa(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail, users: FakeUsers
) -> None:
    result = create(_principal(), _command(assignee_id="u-2"), correlation_id="c-1")

    task = result.task
    assert result.created is True
    assert (task.created_by, task.assignee_id, task.reminder) == ("u-1", "u-2", False)
    assert (task.assignee_property_id, task.assignee_sector_id) == ("p-1", "s-governanca")
    assert (task.created_by_property_id, task.created_by_sector_id) == ("p-1", "s-recepcao")
    assert uow.tasks.rows["t-1"] == task
    # Uma chamada so, com quem cria e o responsavel.
    assert users.lookups == [["u-1", "u-2"]]
    assert [event.action for event in audit.list_events()] == [AuditAction.TASK_CREATED]


@pytest.mark.parametrize("assignee", ["u-outra", "u-inativo", "u-inexistente", "u-sem-vinculo"])
def test_responsavel_inelegivel_e_recusado_com_a_mesma_razao(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail, assignee: str
) -> None:
    with pytest.raises(InvalidFieldError) as error:
        create(_principal(), _command(assignee_id=assignee), correlation_id=None)

    assert (error.value.field, error.value.reason) == ("assigneeId", "assignee_not_eligible")
    assert uow.tasks.rows == {} and uow.history.entries == []
    assert audit.list_events() == []


def test_quem_cria_sem_vinculo_nao_atribui(create: CreateTask, uow: MemoryUnitOfWork) -> None:
    with pytest.raises(InvalidFieldError):
        create(_principal("u-sem-vinculo"), _command(assignee_id="u-2"), correlation_id=None)

    assert uow.tasks.rows == {}


@pytest.mark.parametrize("assignee", [None, "u-1"])
def test_lembrete_nao_consulta_usuarios(
    create: CreateTask, users: FakeUsers, assignee: str | None
) -> None:
    task = create(_principal(), _command(assignee_id=assignee), correlation_id=None).task

    assert task.reminder is True
    assert users.lookups == []
    assert (task.assignee_property_id, task.created_by_property_id) == (None, None)


def test_repeticao_nao_consulta_usuarios(create: CreateTask, users: FakeUsers) -> None:
    first = create(_principal(), _command(assignee_id="u-2"), correlation_id=None)
    users.lookups.clear()

    again = create(_principal(), _command(assignee_id="u-2"), correlation_id=None)

    assert again.created is False and again.task == first.task
    assert users.lookups == []


def test_titulo_invalido_nao_consulta_usuarios(create: CreateTask, users: FakeUsers) -> None:
    with pytest.raises(InvalidTaskFieldError):
        create(_principal(), _command(title="  ", assignee_id="u-2"), correlation_id=None)

    assert users.lookups == []


def test_usuarios_indisponivel_nao_grava_nada(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail, users: FakeUsers
) -> None:
    users.down = True

    with pytest.raises(DependencyUnavailableError):
        create(_principal(), _command(assignee_id="u-2"), correlation_id=None)

    assert uow.tasks.rows == {} and uow.history.entries == []
    assert audit.list_events() == []


def test_pedido_concorrente_com_colega_devolve_a_tarefa_do_primeiro(
    create: CreateTask, uow: MemoryUnitOfWork, audit: InMemoryAuditTrail
) -> None:
    winner = replace(
        create(_principal(), _command(assignee_id="u-2"), correlation_id=None).task, id="t-0"
    )
    uow.tasks.rows.clear()
    uow.history.entries.clear()
    uow.tasks.concurrent = winner
    events_before = len(audit.list_events())

    result = create(_principal(), _command(assignee_id="u-2"), correlation_id=None)

    assert result.created is False and result.task == winner
    assert uow.history.entries == []
    assert len(audit.list_events()) == events_before
