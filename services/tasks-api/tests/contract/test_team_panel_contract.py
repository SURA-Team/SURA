"""Contrato de `getTeamAccess` e `getTeamPanel` (SPEC-038, T013 e T033).

Cenarios 1.1, 1.3, 1.4 e 1.6 da historia de usuario 1 e 4.1 e 4.2 da historia 4: as
respostas seguem `TeamAccessEnvelope`, `TeamPanelEnvelope` e os exemplos de erro do
contrato. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_error_example, assert_matches
from stored_tasks import freeze_clock, store_one
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres
from team_support import ACCESS, HOTEL, KITCHEN, MANAGER, PANEL, RECEPTION, set_up_team

from tasks_api.domain.permissions import TASKS_CREATE, TASKS_UPDATE

pytestmark = requires_postgres


@pytest.fixture(autouse=True)
def _team(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    set_up_team(tasks_app)


def _get(tasks_app: TasksTestApp, url: str, user_id: str = MANAGER, **params: Any) -> Any:
    return tasks_app.client.get(url, params=params, headers=full_token(user_id))


# getTeamAccess


@pytest.mark.parametrize(("user_id", "expected"), [(MANAGER, True), ("ana", False)])
def test_acesso_diz_se_quem_pede_e_gestor(
    tasks_app: TasksTestApp, user_id: str, expected: bool
) -> None:
    response = _get(tasks_app, ACCESS, user_id)

    assert response.status_code == 200
    assert_matches(response.json(), "TeamAccessEnvelope")
    assert response.json()["data"] == {"isManager": expected}


def test_acesso_sem_permissao_de_leitura_e_403(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(ACCESS, headers=token(MANAGER, TASKS_CREATE, TASKS_UPDATE))

    assert_error_example(response, 403, "Forbidden")


def test_acesso_com_estrutura_fora_e_503(tasks_app: TasksTestApp) -> None:
    tasks_app.managed_units.down = True

    assert_error_example(_get(tasks_app, ACCESS), 503, "ServiceUnavailable")


def _assert_400(response: Any, field: str, reason: str | None) -> None:
    assert response.status_code == 400, response.text
    assert_matches(response.json(), "Error")
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field} | ({"reason": reason} if reason else {})


def test_acesso_recusa_parametro_desconhecido(tasks_app: TasksTestApp) -> None:
    _assert_400(_get(tasks_app, ACCESS, x="1"), "x", None)


# getTeamPanel


def test_cenario_1_1_painel_segue_o_contrato(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, created_by="rita", assignee_id="ana")

    response = _get(tasks_app, PANEL)

    assert response.status_code == 200
    assert_matches(response.json(), "TeamPanelEnvelope")
    assert response.json()["data"]["units"] == [
        {
            "propertyId": HOTEL,
            "propertyName": "Hotel Batel",
            "sectorId": RECEPTION,
            "sectorName": "Recepção",
        }
    ]


def test_cenario_1_3_percentual_nulo_vai_no_corpo(tasks_app: TasksTestApp) -> None:
    response = _get(tasks_app, PANEL)

    assert_matches(response.json(), "TeamPanelEnvelope")
    assert "onTimePercent" in response.json()["data"]["indicators"]
    assert response.json()["data"]["indicators"]["onTimePercent"] is None


def test_cenario_1_4_pessoa_sem_posicao_nem_ranking(tasks_app: TasksTestApp) -> None:
    member = _get(tasks_app, PANEL).json()["data"]["members"][0]

    assert set(member) == {
        "id",
        "name",
        "jobTitleName",
        "propertyName",
        "photoUrl",
        "openCount",
        "overdueCount",
        "canAssign",
    }


def test_cenario_1_6_quem_nao_e_gestor_recebe_403_sem_detalhe(tasks_app: TasksTestApp) -> None:
    response = _get(tasks_app, PANEL, "ana")

    assert_error_example(response, 403, "TeamForbidden")
    assert response.json()["error"]["details"] == {}


def test_painel_sem_permissao_de_leitura_e_403_forbidden(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(PANEL, headers=token(MANAGER, TASKS_CREATE))

    assert_error_example(response, 403, "Forbidden")
    assert response.json()["error"]["details"] == {"requiredPermission": "tasks.tasks.read"}


def test_painel_com_token_recusado_e_401(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(PANEL, headers={"Authorization": "Bearer recusado"})

    assert_error_example(response, 401, "AccessTokenFailed")


@pytest.mark.parametrize("down", ["managed_units", "users"])
def test_painel_com_dependencia_fora_e_503(tasks_app: TasksTestApp, down: str) -> None:
    getattr(tasks_app, down).down = True

    assert_error_example(_get(tasks_app, PANEL), 503, "ServiceUnavailable")


# Filtro (historia de usuario 4)


def test_cenario_4_2_filtro_por_unidade_do_gestor(tasks_app: TasksTestApp) -> None:
    tasks_app.managed_units.give(MANAGER, HOTEL, KITCHEN, sector_name="Cozinha")

    response = _get(tasks_app, PANEL, propertyId=HOTEL, sectorId=KITCHEN)

    assert response.status_code == 200
    assert_matches(response.json(), "TeamPanelEnvelope")
    assert [member["id"] for member in response.json()["data"]["members"]] == ["zeca"]
    assert len(response.json()["data"]["units"]) == 2


@pytest.mark.parametrize(
    ("params", "field", "reason"),
    [
        # A unidade existe, mas o gestor nao responde por ela.
        ({"propertyId": HOTEL, "sectorId": KITCHEN}, "sectorId", "invalid_format"),
        ({"propertyId": "hotel-2"}, "propertyId", "invalid_format"),
        ({"sectorId": RECEPTION}, "propertyId", "required"),
        ({"propertyId": ""}, "propertyId", "invalid_format"),
        ({"propertyId": "p" * 65}, "propertyId", "invalid_format"),
        ({"setor": RECEPTION}, "setor", None),
    ],
)
def test_cenario_4_2_unidade_que_nao_e_do_gestor_ou_mal_formada_e_400(
    tasks_app: TasksTestApp, params: dict[str, str], field: str, reason: str | None
) -> None:
    _assert_400(_get(tasks_app, PANEL, **params), field, reason)
