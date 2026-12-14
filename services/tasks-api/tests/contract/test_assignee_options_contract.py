"""Contrato de `listAssigneeOptions` (`GET /api/v1/tasks/assignee-options`; T051).

Cenarios 2.1 e 2.7 da historia de usuario 2 e D5, com Usuarios, Estrutura e Arquivos
dublados. As respostas sao conferidas com o esquema do contrato. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_matches
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres

from tasks_api.domain.permissions import TASKS_READ

pytestmark = requires_postgres

URL = "/api/v1/tasks/assignee-options"


@pytest.fixture
def colleagues(tasks_app: TasksTestApp) -> TasksTestApp:
    users = tasks_app.users
    users.put("u-1", property_id="p-1", name="Carla Dias")
    users.put("u-2", property_id="p-1", name="Ana Souza", photo_file_id="f-2", job_title_id="j-1")
    users.put("u-3", property_id="p-1", name="Bruno Lima")
    users.put("u-4", property_id="p-2", name="Ana de Outra Propriedade")
    users.put("u-5", status="inactive", property_id="p-1", name="Ana Inativa")
    users.put("u-sem-vinculo", name="Davi Neto")
    return tasks_app


def _list(tasks_app: TasksTestApp, user_id: str = "u-1", **params: Any) -> Any:
    return tasks_app.client.get(URL, params=params, headers=full_token(user_id))


def test_cenario_2_1_colegas_ativos_da_propriedade_sem_quem_pede(
    colleagues: TasksTestApp,
) -> None:
    response = _list(colleagues)

    assert response.status_code == 200
    assert_matches(response.json(), "AssigneeOptionPage")
    data = response.json()["data"]
    assert data["items"] == [
        {
            "id": "u-2",
            "name": "Ana Souza",
            "jobTitleName": "Cargo j-1",
            "photoUrl": "https://arquivos.local/f-2?assinatura=x",
        },
        {"id": "u-3", "name": "Bruno Lima"},
    ]
    assert data["pagination"] == {"page": 1, "pageSize": 50, "totalItems": 2, "totalPages": 1}


def test_busca_e_repassada_a_usuarios(colleagues: TasksTestApp) -> None:
    response = _list(colleagues, search="ANA")

    assert [item["id"] for item in response.json()["data"]["items"]] == ["u-2"]


def test_arquivos_indisponivel_tira_so_a_foto(colleagues: TasksTestApp) -> None:
    colleagues.photos.down = True

    response = _list(colleagues)

    assert response.status_code == 200
    assert_matches(response.json(), "AssigneeOptionPage")
    ana = response.json()["data"]["items"][0]
    assert "photoUrl" not in ana and ana["jobTitleName"] == "Cargo j-1"


def test_estrutura_indisponivel_tira_so_o_cargo(colleagues: TasksTestApp) -> None:
    colleagues.job_titles.down = True

    response = _list(colleagues)

    assert response.status_code == 200
    ana = response.json()["data"]["items"][0]
    assert "jobTitleName" not in ana and "photoUrl" in ana


def test_usuarios_indisponivel_da_503(colleagues: TasksTestApp) -> None:
    colleagues.users.down = True

    response = _list(colleagues)

    assert response.status_code == 503
    assert_matches(response.json(), "Error")


def test_sem_vinculo_oficial_a_lista_vem_vazia(colleagues: TasksTestApp) -> None:
    response = _list(colleagues, user_id="u-sem-vinculo")

    assert response.status_code == 200
    assert_matches(response.json(), "AssigneeOptionPage")
    assert response.json()["data"] == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 50, "totalItems": 0, "totalPages": 0},
    }


def test_cenario_2_7_propriedade_sem_colegas_a_lista_vem_vazia(
    colleagues: TasksTestApp,
) -> None:
    response = _list(colleagues, user_id="u-4")

    assert response.status_code == 200
    assert response.json()["data"]["items"] == []


def test_sem_tasks_create_da_403(colleagues: TasksTestApp) -> None:
    response = colleagues.client.get(URL, headers=token("u-1", TASKS_READ))

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"]["requiredPermission"] == "tasks.tasks.create"
    assert colleagues.users.lookups == []


def test_sem_token_da_401(colleagues: TasksTestApp) -> None:
    assert colleagues.client.get(URL).status_code == 401


@pytest.mark.parametrize(
    "params",
    [
        {"search": "a"},
        {"search": "x" * 101},
        {"page": 0},
        {"pageSize": 0},
        {"pageSize": 101},
        {"desconhecido": "valor"},
    ],
    ids=["search-1", "search-101", "page-0", "pageSize-0", "pageSize-101", "desconhecido"],
)
def test_parametro_invalido_da_400(colleagues: TasksTestApp, params: dict[str, Any]) -> None:
    response = _list(colleagues, **params)

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_page_size_e_repassado(colleagues: TasksTestApp) -> None:
    # Pela ordem do nome: Ana (u-2), Bruno (u-3) e Carla (u-1, quem pede).
    response = _list(colleagues, pageSize=1, page=2)

    assert response.json()["data"]["pagination"]["pageSize"] == 1
    assert [item["id"] for item in response.json()["data"]["items"]] == ["u-3"]
