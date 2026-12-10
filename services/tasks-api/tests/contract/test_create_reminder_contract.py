"""Contrato de `createTask` no caminho do lembrete (`POST /api/v1/tasks`; T032).

Cenarios 1.1 a 1.3 da historia de usuario 1 e a idempotencia (D8). As respostas sao
conferidas com o esquema do contrato oficial. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_matches
from sqlalchemy import func, select
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.infrastructure.database.models import TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"


def _create(
    tasks_app: TasksTestApp,
    body: dict[str, Any],
    *,
    user_id: str = "u-1",
    key: str | None = "chave-1",
) -> Any:
    headers = full_token(user_id)
    if key is not None:
        headers["Idempotency-Key"] = key
    return tasks_app.client.post(URL, json=body, headers=headers)


def _count(tasks_app: TasksTestApp) -> int:
    with tasks_app.session_factory() as session:
        return session.execute(select(func.count()).select_from(TaskModel)).scalar_one()


def _assert_validation(response: Any, field: str, reason: str | None) -> None:
    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == field
    if reason is not None:
        assert error["details"]["reason"] == reason


def test_cenario_1_1_so_com_titulo_cria_o_lembrete(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Conferir o estoque de amenities"})

    assert response.status_code == 201
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert response.headers["Location"] == f"/api/v1/tasks/{data['id']}"
    assert data["title"] == "Conferir o estoque de amenities"
    assert data["status"] == "todo"
    assert data["reminder"] is True
    assert data["createdById"] == data["assigneeId"] == "u-1"
    assert data["overdue"] is False
    for absent in ("description", "dueDate", "dueTime", "source", "completedAt"):
        assert absent not in data


def test_responsavel_igual_a_quem_cria_tambem_e_lembrete(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Ligar para o fornecedor", "assigneeId": "u-1"})

    assert response.status_code == 201
    assert response.json()["data"]["reminder"] is True


@pytest.mark.parametrize("due_time", ["13:00", None])
def test_cenario_1_2_com_descricao_e_prazo(
    tasks_app: TasksTestApp, due_time: str | None
) -> None:
    body = {
        "title": "Revisar a escala",
        "description": "Conferir as folgas de dezembro.",
        "dueDate": "2099-12-05",
    }
    if due_time is not None:
        body["dueTime"] = due_time

    response = _create(tasks_app, body)

    assert response.status_code == 201
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert data["description"] == "Conferir as folgas de dezembro."
    assert data["dueDate"] == "2099-12-05"
    assert data.get("dueTime") == due_time
    assert data["reminder"] is True
    assert data["overdue"] is False


def test_titulo_tem_os_espacos_das_pontas_retirados(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "  Repor toalhas  "})

    assert response.json()["data"]["title"] == "Repor toalhas"


def test_descricao_vazia_fica_ausente(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Repor toalhas", "description": ""})

    assert response.status_code == 201
    assert "description" not in response.json()["data"]


def test_prazo_no_passado_e_aceito_e_nasce_atrasado(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Pagar a conta", "dueDate": "2020-01-01"})

    assert response.status_code == 201
    assert response.json()["data"]["overdue"] is True


@pytest.mark.parametrize(
    "body",
    [{}, {"title": ""}, {"title": "   "}],
    ids=["ausente", "vazio", "so-espacos"],
)
def test_cenario_1_3_titulo_ausente_ou_vazio_da_400(
    tasks_app: TasksTestApp, body: dict[str, Any]
) -> None:
    _assert_validation(_create(tasks_app, body), "title", "required")
    assert _count(tasks_app) == 0


@pytest.mark.parametrize(
    "title", ["Linha 1\nLinha 2", "x" * 201], ids=["quebra-de-linha", "longo-demais"]
)
def test_titulo_com_quebra_ou_longo_demais_da_400(tasks_app: TasksTestApp, title: str) -> None:
    _assert_validation(_create(tasks_app, {"title": title}), "title", "invalid_format")


def test_hora_sem_data_da_400(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Abrir o caixa", "dueTime": "08:00"})

    _assert_validation(response, "dueTime", "due_time_without_date")
    assert _count(tasks_app) == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("dueDate", "2026-02-31"),
        ("dueDate", "05/12/2026"),
        ("dueTime", "24:00"),
        ("dueTime", "8:00"),
        ("description", "x" * 4001),
        ("assigneeId", ""),
        ("description", None),
    ],
)
def test_campo_com_formato_invalido_da_400(
    tasks_app: TasksTestApp, field: str, value: Any
) -> None:
    body = {"title": "Abrir o caixa", "dueDate": "2099-12-05", field: value}

    _assert_validation(_create(tasks_app, body), field, "invalid_format")


def test_campo_desconhecido_da_400(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Abrir o caixa", "priority": "high"})

    _assert_validation(response, "priority", None)


def test_sem_idempotency_key_da_400(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Abrir o caixa"}, key=None)

    _assert_validation(response, "Idempotency-Key", "required")
    assert _count(tasks_app) == 0


def test_idempotency_key_longa_demais_da_400(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Abrir o caixa"}, key="k" * 256)

    _assert_validation(response, "Idempotency-Key", "invalid_format")


def test_pedido_repetido_devolve_200_com_a_mesma_tarefa(tasks_app: TasksTestApp) -> None:
    first = _create(tasks_app, {"title": "Abrir o caixa"})

    again = _create(tasks_app, {"title": "Outro titulo, ignorado"})

    assert again.status_code == 200
    assert_matches(again.json(), "TaskEnvelope")
    assert again.json()["data"] == first.json()["data"]
    assert _count(tasks_app) == 1


def test_a_mesma_chave_de_outra_pessoa_cria_outra_tarefa(tasks_app: TasksTestApp) -> None:
    first = _create(tasks_app, {"title": "Abrir o caixa"}, user_id="u-1")

    other = _create(tasks_app, {"title": "Abrir o caixa"}, user_id="u-2")

    assert other.status_code == 201
    assert other.json()["data"]["id"] != first.json()["data"]["id"]
    assert _count(tasks_app) == 2
