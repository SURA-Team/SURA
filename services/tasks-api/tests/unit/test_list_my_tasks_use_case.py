"""Caso de uso `ListMyTasks` (SPEC-036, T027; D3, D10, D11, D17 e D22)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task
from stubs import FakeJobTitles, FakePhotoUrls, FakeUsers

from tasks_api.application.list_my_tasks import ListMyTasks, TaskListPageView
from tasks_api.application.task_people import TaskPeople
from tasks_api.domain.my_tasks import BoxCounts, TaskBox, TaskSection
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import DueGroup, Task, TaskStatus

TODAY = date(2026, 12, 8)


class Scenario:
    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.users = FakeUsers()
        self.photos = FakePhotoUrls()
        for user_id in ("ana", "bruno", "carla"):
            self.users.put(user_id, name=user_id.title(), photo_file_id=f"foto-{user_id}")
        self.now = NOW

    def put(self, **changes: object) -> Task:
        task = build_task(**changes)
        self.uow.tasks.rows[task.id] = task
        return task

    def list(
        self,
        user_id: str,
        box: TaskBox,
        section: TaskSection = TaskSection.OPEN,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> TaskListPageView:
        use_case = ListMyTasks(
            self.uow,
            TaskPeople(self.users, self.photos, FakeJobTitles()),
            time_zone="America/Sao_Paulo",
            now=lambda: self.now,
        )
        return use_case(
            Principal(user_id, ()),
            box=box,
            section=section,
            page=page,
            page_size=page_size,
            correlation_id="c-1",
        )


@pytest.fixture
def scenario() -> Scenario:
    return Scenario()


def test_grupo_atraso_e_contagens_no_fuso_do_servico(scenario: Scenario) -> None:
    # 01:00 UTC de 09/12 ainda e 22:00 de 08/12 em Sao Paulo.
    scenario.now = datetime(2026, 12, 9, 1, 0, tzinfo=UTC)
    today = scenario.put(due_date=TODAY)
    at_ten = scenario.put(due_date=TODAY, due_time=time(22, 0))
    late = scenario.put(due_date=TODAY, due_time=time(21, 59))
    tomorrow = scenario.put(due_date=TODAY + timedelta(days=1))
    undated = scenario.put()

    view = scenario.list("bruno", TaskBox.RECEIVED)

    assert [(item.task.id, item.due_group, item.overdue) for item in view.items] == [
        (late.id, DueGroup.OVERDUE, True),
        (at_ten.id, DueGroup.TODAY, False),
        (today.id, DueGroup.TODAY, False),
        (tomorrow.id, DueGroup.UPCOMING, False),
        (undated.id, DueGroup.NO_DUE_DATE, False),
    ]
    assert view.counts == BoxCounts(overdue=1, today=2, upcoming=1, no_due_date=1)
    assert (view.total_items, view.total_pages) == (5, 1)


def test_cada_bloco_mostra_a_sua_pessoa_sem_foto(scenario: Scenario) -> None:
    sent = scenario.put()
    returned = scenario.put(created_at=NOW + timedelta(minutes=1), **RETURNED_BY_BRUNO)
    scenario.put(assignee_id="ana")

    received = scenario.list("bruno", TaskBox.RECEIVED)
    assert [item.person.id for item in received.items if item.person] == ["ana"]

    view = scenario.list("ana", TaskBox.SENT)
    people = {item.task.id: item.person for item in view.items}
    # Na devolvida, a pessoa e quem devolveu (D22).
    assert [people[task.id].name for task in (sent, returned)] == ["Bruno", "Bruno"]
    assert all(person.photo_url is None for person in people.values())

    scenario.users.lookups.clear()
    reminders = scenario.list("ana", TaskBox.REMINDERS)
    assert [item.person for item in reminders.items] == [None]
    # Em Lembretes nao ha pessoa a procurar; em nenhum bloco, foto (D17).
    assert scenario.users.lookups == []
    assert scenario.photos.calls == []


def test_uma_chamada_a_usuarios_por_pagina(scenario: Scenario) -> None:
    scenario.put()
    scenario.put()
    scenario.put(created_by="carla")

    scenario.list("bruno", TaskBox.RECEIVED)

    assert [sorted(ids) for ids in scenario.users.lookups] == [["ana", "carla"]]


def test_usuarios_fora_do_ar_tira_so_a_pessoa(scenario: Scenario) -> None:
    task = scenario.put()
    scenario.users.down = True

    view = scenario.list("bruno", TaskBox.RECEIVED)

    assert [(item.task.id, item.person) for item in view.items] == [(task.id, None)]


def test_concluidas_contam_30_dias_como_instante(scenario: Scenario) -> None:
    def done(age: timedelta) -> Task:
        return scenario.put(status=TaskStatus.DONE, completed_at=NOW - age)

    limit = done(timedelta(days=30))
    recent = done(timedelta(days=1))
    done(timedelta(days=30, seconds=1))

    view = scenario.list("bruno", TaskBox.RECEIVED, TaskSection.COMPLETED)

    assert [item.task.id for item in view.items] == [recent.id, limit.id]
    assert [(item.due_group, item.overdue) for item in view.items] == [(None, False)] * 2
    assert (view.counts.completed, view.total_items) == (2, 2)


def test_pagina_alem_da_ultima_devolve_a_ultima(scenario: Scenario) -> None:
    for minute in range(5):
        scenario.put(created_at=NOW + timedelta(minutes=minute))

    view = scenario.list("bruno", TaskBox.RECEIVED, page=9, page_size=2)

    assert (view.page, view.total_pages, view.total_items, len(view.items)) == (3, 3, 5, 1)


def test_bloco_vazio_mantem_a_pagina_pedida(scenario: Scenario) -> None:
    view = scenario.list("bruno", TaskBox.SENT, page=3)

    assert (view.items, view.counts) == ((), BoxCounts())
    assert (view.page, view.total_pages, view.total_items) == (3, 0, 0)
    assert scenario.users.lookups == []
