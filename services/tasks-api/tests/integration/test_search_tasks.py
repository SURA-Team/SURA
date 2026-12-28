"""`searchTasks` contra o PostgreSQL: historia 1 da SPEC-039 (T007).

Cenarios 1.1, 1.2, 1.4, 1.5 e 1.8, e o caso de borda da origem no Chat. O texto passa pelo
indice de texto de verdade (`to_tsvector`/`to_tsquery`). Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import date, time, timedelta
from typing import Any

import pytest
from stored_tasks import NOW, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.task import SourceType, TaskSource, TaskStatus

pytestmark = requires_postgres

URL = "/api/v1/tasks/search"
TODAY = date(2026, 12, 8)


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno", "carla"):
        tasks_app.users.put(user_id, name=user_id.title(), photo_file_id=f"foto-{user_id}")


def search(tasks_app: TasksTestApp, user_id: str, **params: Any) -> dict[str, Any]:
    response = tasks_app.client.get(URL, params=params, headers=full_token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def ids(data: dict[str, Any]) -> list[str]:
    return [item["id"] for item in data["items"]]


def test_cenario_1_1_resultado_com_prazo_status_pessoas_e_bloco(tasks_app: TasksTestApp) -> None:
    task = store_one(
        tasks_app,
        title="Trocar lâmpada do 204",
        due_date=TODAY + timedelta(days=2),
        due_time=time(9, 30),
    )

    (item,) = search(tasks_app, "ana", q="lampada")["items"]

    assert item["id"] == task.id
    assert (item["title"], item["status"], item["box"]) == ("Trocar lâmpada do 204", "todo", "sent")
    assert (item["dueDate"], item["dueTime"], item["overdue"]) == ("2026-12-10", "09:30", False)
    assert item["createdBy"] == {
        "id": "ana",
        "name": "Ana",
        "photoUrl": "https://arquivos.local/foto-ana?assinatura=x",
    }
    assert item["assignee"]["name"] == "Bruno"
    assert (item["reminder"], item["returned"], item["version"]) == (False, False, 1)


@pytest.mark.parametrize("query", ["lampada", "LÂMPADA", "Lâmpada", "lamp"])
def test_cenario_1_2_maiusculas_e_acentos_nao_importam(
    tasks_app: TasksTestApp, query: str
) -> None:
    task = store_one(tasks_app, title="Trocar Lâmpada")
    store_one(tasks_app, title="Repor toalhas")

    assert ids(search(tasks_app, "ana", q=query)) == [task.id]


def test_cenario_1_2_procura_na_descricao_e_so_pelo_comeco_da_palavra(
    tasks_app: TasksTestApp,
) -> None:
    task = store_one(tasks_app, title="Manutenção", description="Trocar a lâmpada do quarto 204")

    assert ids(search(tasks_app, "ana", q="quarto 204")) == [task.id]
    assert ids(search(tasks_app, "ana", q="ampada")) == []
    assert ids(search(tasks_app, "ana", q="quarto 305")) == []


def test_so_simbolos_nao_encontra_nada(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Trocar lâmpada")

    data = search(tasks_app, "ana", q="?!")

    assert (data["items"], data["pagination"]["totalItems"]) == ([], 0)


def test_cenario_1_4_abertas_pelo_prazo_e_depois_concluidas_da_mais_recente(
    tasks_app: TasksTestApp,
) -> None:
    def make(**changes: Any) -> str:
        return store_one(tasks_app, title="Vistoria", **changes).id

    no_due = make()
    tomorrow = make(due_date=TODAY + timedelta(days=1))
    today_whole_day = make(due_date=TODAY)
    today_morning = make(due_date=TODAY, due_time=time(8, 0))
    overdue = make(due_date=TODAY - timedelta(days=3), status=TaskStatus.IN_PROGRESS)
    done_old = make(status=TaskStatus.DONE, completed_at=NOW - timedelta(days=60))
    done_recent = make(
        status=TaskStatus.DONE, completed_at=NOW - timedelta(days=1), due_date=TODAY
    )

    assert ids(search(tasks_app, "ana", q="vistoria")) == [
        overdue,
        today_morning,
        today_whole_day,
        tomorrow,
        no_due,
        done_recent,
        done_old,
    ]


def test_cenario_1_5_concluida_ha_mais_de_30_dias_aparece_na_busca(
    tasks_app: TasksTestApp,
) -> None:
    old = store_one(
        tasks_app,
        title="Trocar lâmpada do 204",
        status=TaskStatus.DONE,
        completed_at=NOW - timedelta(days=40),
    )

    assert ids(search(tasks_app, "ana", q="lampada")) == [old.id]
    # E nao em Minhas tarefas (SPEC-036, FR-004).
    listing = tasks_app.client.get(
        "/api/v1/tasks", params={"box": "sent", "section": "completed"}, headers=full_token("ana")
    )
    assert listing.json()["data"]["items"] == []


def test_cenario_1_8_paginas_sem_repetir_nem_faltar(tasks_app: TasksTestApp) -> None:
    stored = {
        store_one(tasks_app, title=f"Lâmpada {index}", due_date=TODAY + timedelta(days=index % 3)).id
        for index in range(7)
    }

    pages = [search(tasks_app, "ana", q="lampada", page=page, pageSize=3) for page in (1, 2, 3)]

    found = [item for data in pages for item in ids(data)]
    assert sorted(found) == sorted(stored)
    assert len(found) == len(set(found)) == 7
    assert pages[0]["pagination"] == {"page": 1, "pageSize": 3, "totalItems": 7, "totalPages": 3}
    # Alem da ultima, devolve a ultima.
    assert search(tasks_app, "ana", q="lampada", page=9, pageSize=3)["pagination"]["page"] == 3


def test_a_busca_nao_procura_na_conversa_de_origem(tasks_app: TasksTestApp) -> None:
    conversation, message = str(uuid.uuid4()), str(uuid.uuid4())
    store_one(
        tasks_app,
        title="Conferir pedido",
        source=TaskSource(SourceType.CHAT_MESSAGE, conversation, message),
    )

    assert ids(search(tasks_app, "ana", q=conversation[:8])) == []
    assert len(ids(search(tasks_app, "ana", q="pedido"))) == 1
