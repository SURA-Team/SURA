"""App de teste e dubles do tasks-api (SPEC-035, T024).

Rodam so com `TASKS_TEST_POSTGRES_URL` (veja `tests/support/tasks_database.py`).
"""

from __future__ import annotations

import pytest
from tasks_app import TasksTestApp
from tasks_database import requires_postgres

from tasks_api.application.errors import DependencyUnavailableError

pytestmark = requires_postgres


def test_app_de_teste_sobe_com_o_banco(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get("/health")

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"]


def test_diretorio_lista_so_os_ativos_da_propriedade(tasks_app: TasksTestApp) -> None:
    users = tasks_app.users
    users.put("u-1", property_id="p-1", name="Ana")
    users.put("u-2", property_id="p-1", name="Bruno")
    users.put("u-3", status="inactive", property_id="p-1")
    users.put("u-4", property_id="p-2")

    page = users.list_by_property(
        "p-1", search=None, page=1, page_size=50, correlation_id=None
    )

    assert [entry.id for entry in page.items] == ["u-1", "u-2"]
    assert page.total_items == 2


def test_dubles_fora_do_ar_ficam_indisponiveis(tasks_app: TasksTestApp) -> None:
    tasks_app.users.down = True
    tasks_app.managers.down = True

    with pytest.raises(DependencyUnavailableError):
        tasks_app.users.lookup(["u-1"], correlation_id=None)
    with pytest.raises(DependencyUnavailableError):
        tasks_app.managers.resolve("p-1", None, None, correlation_id=None)
