"""Painel da equipe no PostgreSQL (SPEC-038, T012; historia de usuario 1 e casos de borda).

Cenarios 1.1, 1.2, 1.3, 1.5 (SC-002) e 1.7, a saida de quem deixa a equipe (FR-009) e os
casos de borda: a devolvida, a que passou ao gestor, a atribuida por alguem de fora e a da
equipe para fora. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest
from stored_tasks import NOW, RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres
from team_support import (
    HOTEL,
    KITCHEN,
    MANAGER,
    PANEL,
    RECEPTION,
    members_of,
    panel,
    set_up_team,
)

from tasks_api.domain.task import TaskStatus

pytestmark = requires_postgres

TODAY = date(2026, 12, 8)
YESTERDAY = TODAY - timedelta(days=1)


@pytest.fixture(autouse=True)
def _team(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    set_up_team(tasks_app)


def _give(tasks_app: TasksTestApp, assignee_id: str, **changes: object) -> None:
    """Tarefa atribuida por "rita", que nao e da equipe, salvo outro `created_by`."""

    store_one(
        tasks_app, **{"created_by": "rita", "assignee_id": assignee_id, **changes}
    )


def _done(completed_at: datetime, **changes: object) -> dict[str, object]:
    return {"status": TaskStatus.DONE, "completed_at": completed_at, **changes}


def test_cenarios_1_1_e_1_2_indicadores_e_numeros_de_cada_pessoa(
    tasks_app: TasksTestApp,
) -> None:
    # Ana: uma aberta no prazo e uma atrasada.
    _give(tasks_app, "ana", due_date=TODAY, due_time=time(18))
    _give(tasks_app, "ana", status=TaskStatus.IN_PROGRESS, due_date=YESTERDAY)
    # Bia: uma sem prazo e uma atrasada, criada por alguem de fora da equipe.
    _give(tasks_app, "bia")
    _give(tasks_app, "bia", created_by="fora", due_date=YESTERDAY)
    # Concluidas de Ana: no prazo (sem hora, ate o fim do dia), fora do prazo (com hora),
    # sem prazo e antes da janela de 30 dias.
    _give(
        tasks_app,
        "ana",
        **_done(datetime(2026, 12, 5, 23, 0, tzinfo=UTC), due_date=date(2026, 12, 5)),
    )
    _give(
        tasks_app,
        "ana",
        **_done(
            datetime(2026, 12, 3, 13, 30, tzinfo=UTC),
            due_date=date(2026, 12, 3),
            due_time=time(10),
        ),
    )
    _give(tasks_app, "ana", **_done(datetime(2026, 12, 1, 12, tzinfo=UTC)))
    _give(
        tasks_app,
        "ana",
        **_done(NOW - timedelta(days=31), due_date=date(2026, 11, 5)),
    )

    data = panel(tasks_app)

    assert data["indicators"] == {
        "open": 4,
        "overdue": 2,
        "completedLast30Days": 3,
        "onTimePercent": 50,
    }
    assert members_of(data) == {"ana": (2, 1), "bia": (2, 1), "carla": (0, 0)}


def test_cenario_1_3_sem_concluida_com_prazo_o_percentual_e_nulo(
    tasks_app: TasksTestApp,
) -> None:
    _give(tasks_app, "ana", **_done(NOW - timedelta(days=2)))

    indicators = panel(tasks_app)["indicators"]

    assert indicators["completedLast30Days"] == 1
    assert indicators["onTimePercent"] is None


def test_cenario_1_5_lembretes_nao_entram(tasks_app: TasksTestApp) -> None:
    _give(tasks_app, "ana", created_by="ana", due_date=YESTERDAY)
    _give(tasks_app, "bia", created_by="bia", **_done(NOW - timedelta(days=1)))

    data = panel(tasks_app)

    assert data["indicators"] == {
        "open": 0,
        "overdue": 0,
        "completedLast30Days": 0,
        "onTimePercent": None,
    }
    assert members_of(data) == {"ana": (0, 0), "bia": (0, 0), "carla": (0, 0)}


def test_cenario_1_7_pessoa_sem_tarefas_aparece_com_zeros(
    tasks_app: TasksTestApp,
) -> None:
    _give(tasks_app, "ana")

    members = {member["id"]: member for member in panel(tasks_app)["members"]}

    assert (members["carla"]["openCount"], members["carla"]["overdueCount"]) == (0, 0)


def test_cenario_1_4_pessoas_pelo_nome_com_cargo_e_foto(
    tasks_app: TasksTestApp,
) -> None:
    # A que tem mais atrasadas nao sobe: a ordem e pelo nome (FR-005).
    for _ in range(3):
        _give(tasks_app, "carla", due_date=YESTERDAY)

    members = panel(tasks_app)["members"]

    assert [member["name"] for member in members] == [
        "Ana Souza",
        "Bia Lima",
        "Carla Mendes",
    ]
    assert members[0]["jobTitleName"] == "Cargo cargo-ana"
    assert members[0]["photoUrl"] == "https://arquivos.local/foto-ana?assinatura=x"


def test_casos_de_borda_que_ficam_fora_do_painel(tasks_app: TasksTestApp) -> None:
    # Devolvida por Ana: sem responsavel.
    store_one(
        tasks_app, **{**RETURNED_BY_BRUNO, "created_by": "rita", "returned_by": "ana"}
    )
    # Passou ao gestor na inativacao: e dele, e ele nao e da propria equipe.
    store_one(tasks_app, created_by="ana", assignee_id=MANAGER)
    # Da equipe para fora: o responsavel nao e da equipe.
    _give(tasks_app, "zeca", created_by="ana", due_date=YESTERDAY)
    # Excluida.
    _give(
        tasks_app,
        "ana",
        deleted_at=NOW,
        deletion_reason="deleted_by_creator",
    )

    data = panel(tasks_app)

    assert data["indicators"]["open"] == 0
    assert MANAGER not in members_of(data)
    assert "zeca" not in members_of(data)


def test_tarefa_atribuida_por_alguem_de_fora_entra(tasks_app: TasksTestApp) -> None:
    _give(tasks_app, "ana", created_by="zeca")

    assert members_of(panel(tasks_app))["ana"] == (1, 0)


def test_cenario_2_5_quem_e_transferido_sai_da_equipe_e_dos_indicadores(
    tasks_app: TasksTestApp,
) -> None:
    _give(tasks_app, "ana", due_date=YESTERDAY)
    _give(tasks_app, "bia")
    assert panel(tasks_app)["indicators"]["open"] == 2

    tasks_app.users.put("ana", "active", HOTEL, KITCHEN, name="Ana Souza")
    data = panel(tasks_app)

    assert "ana" not in members_of(data)
    assert data["indicators"]["open"] == 1
    assert data["indicators"]["overdue"] == 0


def test_quem_fica_inativo_sai_da_equipe(tasks_app: TasksTestApp) -> None:
    tasks_app.users.put("bia", "inactive", HOTEL, RECEPTION, name="Bia Lima")

    assert "bia" not in members_of(panel(tasks_app))


def test_troca_do_responsavel_principal_passa_o_painel_ao_novo(
    tasks_app: TasksTestApp,
) -> None:
    tasks_app.managed_units.units.pop(MANAGER)
    tasks_app.managed_units.give("ana", HOTEL, RECEPTION)

    previous = tasks_app.client.get(PANEL, headers=full_token(MANAGER))
    data = panel(tasks_app, "ana")

    assert previous.status_code == 403
    assert previous.json()["error"]["code"] == "TASK_TEAM_NOT_MANAGER"
    # O novo gestor nao entra na propria equipe, e o anterior, agora da Recepcao, entra.
    assert set(members_of(data)) == {MANAGER, "bia", "carla"}


@pytest.mark.parametrize("down", ["managed_units", "users"])
def test_estrutura_ou_usuarios_fora_do_ar_da_503(
    tasks_app: TasksTestApp, down: str
) -> None:
    getattr(tasks_app, down).down = True

    response = tasks_app.client.get(PANEL, headers=full_token(MANAGER))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_cargo_e_foto_degradam_sem_derrubar_o_painel(tasks_app: TasksTestApp) -> None:
    tasks_app.job_titles.down = True
    tasks_app.photos.down = True

    members = panel(tasks_app)["members"]

    assert members
    assert all(
        "jobTitleName" not in member and "photoUrl" not in member for member in members
    )


def test_generated_at_e_a_hora_do_calculo(tasks_app: TasksTestApp) -> None:
    assert panel(tasks_app)["generatedAt"] == "2026-12-08T15:00:00Z"


def test_equipe_acima_de_200_pessoas_conta_todas_nos_indicadores(
    tasks_app: TasksTestApp,
) -> None:
    # D9: a lista para em 200 pessoas, mas os indicadores sao da equipe inteira.
    for number in range(200):
        tasks_app.users.put(
            f"extra-{number:03d}", "active", HOTEL, RECEPTION, name=f"Zz Pessoa {number:03d}"
        )
    # A ultima pela ordem do nome fica fora da lista, mas a tarefa atrasada dela conta.
    _give(tasks_app, "extra-199", due_date=YESTERDAY)
    _give(tasks_app, "ana")

    data = panel(tasks_app)

    assert len(data["members"]) == 200
    assert "extra-199" not in members_of(data)
    assert data["indicators"]["open"] == 2
    assert data["indicators"]["overdue"] == 1
