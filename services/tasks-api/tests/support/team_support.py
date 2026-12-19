"""Apoio dos testes do Painel da equipe (SPEC-038): o gestor, as unidades e as pessoas.

`gestor` responde pela Recepcao do Hotel 1. Ana, Bia e Carla sao da Recepcao; Zeca e da
Cozinha, fora da equipe. Todos sao do Hotel 1, como o gestor, entao `canAssign` vale para os
da equipe. As tarefas sao gravadas direto no banco (`stored_tasks.store_one`).
"""

from __future__ import annotations

from typing import Any

from tasks_app import TasksTestApp, full_token

MANAGER = "gestor"
HOTEL = "hotel-1"
RECEPTION = "recepcao"
KITCHEN = "cozinha"
PANEL = "/api/v1/tasks/team"
ACCESS = "/api/v1/tasks/team/access"


def member_tasks_url(user_id: str) -> str:
    return f"/api/v1/tasks/team/members/{user_id}/tasks"


def set_up_team(tasks_app: TasksTestApp) -> None:
    tasks_app.managed_units.give(
        MANAGER, HOTEL, RECEPTION, property_name="Hotel Batel", sector_name="Recepção"
    )
    people = [
        (MANAGER, RECEPTION, "Gestor Geral"),
        ("ana", RECEPTION, "Ana Souza"),
        ("bia", RECEPTION, "Bia Lima"),
        ("carla", RECEPTION, "Carla Mendes"),
        ("zeca", KITCHEN, "Zeca Rocha"),
    ]
    for user_id, sector, name in people:
        tasks_app.users.put(
            user_id,
            "active",
            HOTEL,
            sector,
            name=name,
            photo_file_id=f"foto-{user_id}",
            job_title_id=f"cargo-{user_id}",
        )


def panel(
    tasks_app: TasksTestApp, user_id: str = MANAGER, **params: Any
) -> dict[str, Any]:
    response = tasks_app.client.get(PANEL, params=params, headers=full_token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def members_of(data: dict[str, Any]) -> dict[str, tuple[int, int]]:
    return {
        member["id"]: (member["openCount"], member["overdueCount"])
        for member in data["members"]
    }
