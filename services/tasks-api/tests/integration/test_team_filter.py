"""Filtro do Painel da equipe por propriedade e setor no PostgreSQL (SPEC-038, T033).

Cenarios 4.1 e 4.2: o gestor de mais de uma equipe ve todas, e o filtro muda os indicadores
e a lista. A unidade que nao e dele e conferida em `test_team_panel_contract.py`. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import date

import pytest
from stored_tasks import freeze_clock, store_one
from tasks_app import TasksTestApp
from tasks_database import requires_postgres
from team_support import (
    HOTEL,
    KITCHEN,
    MANAGER,
    RECEPTION,
    members_of,
    panel,
    set_up_team,
)

pytestmark = requires_postgres

OTHER_HOTEL = "hotel-2"
HOUSEKEEPING = "governanca"
YESTERDAY = date(2026, 12, 7)


@pytest.fixture(autouse=True)
def _two_properties(tasks_app: TasksTestApp) -> None:
    """Gestor da Recepcao e da Cozinha do Hotel 1 e da Governanca do Hotel 2."""

    freeze_clock(tasks_app)
    set_up_team(tasks_app)
    tasks_app.managed_units.give(
        MANAGER, HOTEL, KITCHEN, property_name="Hotel Batel", sector_name="Cozinha"
    )
    tasks_app.managed_units.give(
        MANAGER,
        OTHER_HOTEL,
        HOUSEKEEPING,
        property_name="Hotel Centro",
        sector_name="Governança",
    )
    tasks_app.users.put("davi", "active", OTHER_HOTEL, HOUSEKEEPING, name="Davi Prado")
    for assignee, due in (("ana", None), ("zeca", YESTERDAY), ("davi", YESTERDAY)):
        store_one(tasks_app, created_by="rita", assignee_id=assignee, due_date=due)


def test_cenario_4_1_sem_filtro_todas_as_pessoas_e_unidades(
    tasks_app: TasksTestApp,
) -> None:
    data = panel(tasks_app)

    assert set(members_of(data)) == {"ana", "bia", "carla", "zeca", "davi"}
    assert [(unit["propertyId"], unit["sectorId"]) for unit in data["units"]] == [
        (HOTEL, RECEPTION),
        (HOTEL, KITCHEN),
        (OTHER_HOTEL, HOUSEKEEPING),
    ]
    assert (data["indicators"]["open"], data["indicators"]["overdue"]) == (3, 2)


def test_cenario_4_2_filtro_por_setor(tasks_app: TasksTestApp) -> None:
    data = panel(tasks_app, propertyId=HOTEL, sectorId=KITCHEN)

    assert members_of(data) == {"zeca": (1, 1)}
    assert (data["indicators"]["open"], data["indicators"]["overdue"]) == (1, 1)
    # As unidades continuam todas, para o filtro.
    assert len(data["units"]) == 3


def test_cenario_4_2_filtro_so_pela_propriedade(tasks_app: TasksTestApp) -> None:
    data = panel(tasks_app, propertyId=HOTEL)

    assert set(members_of(data)) == {"ana", "bia", "carla", "zeca"}
    assert (data["indicators"]["open"], data["indicators"]["overdue"]) == (2, 1)


def test_quem_e_de_outra_propriedade_nao_pode_receber_atribuicao(
    tasks_app: TasksTestApp,
) -> None:
    members = {member["id"]: member for member in panel(tasks_app)["members"]}

    assert members["davi"]["canAssign"] is False
    assert members["davi"]["propertyName"] == "Hotel Centro"
    assert members["zeca"]["canAssign"] is True
    assert members["zeca"]["propertyName"] == "Hotel Batel"


def test_usuarios_e_chamado_uma_vez_por_propriedade(tasks_app: TasksTestApp) -> None:
    tasks_app.users.team_listings.clear()

    panel(tasks_app)

    assert sorted(tasks_app.users.team_listings) == [
        (HOTEL, (RECEPTION, KITCHEN)),
        (OTHER_HOTEL, (HOUSEKEEPING,)),
    ]


def test_quem_sai_do_setor_filtrado_sai_do_filtro(tasks_app: TasksTestApp) -> None:
    tasks_app.users.put("zeca", "active", HOTEL, RECEPTION, name="Zeca Rocha")

    data = panel(tasks_app, propertyId=HOTEL, sectorId=KITCHEN)

    assert members_of(data) == {}
    assert data["indicators"]["open"] == 0
