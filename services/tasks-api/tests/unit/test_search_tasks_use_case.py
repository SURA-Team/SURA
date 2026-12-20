"""Casos de uso da busca, com o repositorio em memoria (SPEC-039, T012, T013, T027 e T006).

`searchTasks`: o bloco, as pessoas que degradam, a ultima pagina, o alcance da equipe
(T020) e a linha de log sem o texto. `listSearchAssignees`: so quem e responsavel do
que a pessoa ve, com o trecho do nome e a ordem pelo nome. A rotina de preenchimento.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task
from stubs import FakeJobTitles, FakeManagedUnits, FakePhotoUrls, FakeUsers

from tasks_api.application.backfill_search_text import BackfillSearchText
from tasks_api.application.errors import DependencyUnavailableError, TeamNotManagerError
from tasks_api.application.list_search_assignees import ListSearchAssignees
from tasks_api.application.ports.search_log import SearchLogEntry
from tasks_api.application.search_tasks import SearchTasks
from tasks_api.application.task_people import TaskPeople
from tasks_api.application.team_scope import TeamScope
from tasks_api.domain.permissions import TASKS_READ, GrantedPermission, Principal
from tasks_api.domain.task_search import SearchBox, SearchFilters, SearchScope

TIME_ZONE = "America/Sao_Paulo"


class MemorySearchLog:
    def __init__(self) -> None:
        self.entries: list[SearchLogEntry] = []

    def record(self, entry: SearchLogEntry) -> None:
        self.entries.append(entry)


def _principal(user_id: str) -> Principal:
    return Principal(user_id=user_id, permissions=(GrantedPermission(TASKS_READ),))


@pytest.fixture
def uow() -> MemoryUnitOfWork:
    return MemoryUnitOfWork()


@pytest.fixture
def users() -> FakeUsers:
    users = FakeUsers()
    for user_id in ("ana", "bruno", "carla"):
        users.put(user_id, name=user_id.title(), photo_file_id=f"foto-{user_id}")
    return users


@pytest.fixture
def photos() -> FakePhotoUrls:
    return FakePhotoUrls()


@pytest.fixture
def log() -> MemorySearchLog:
    return MemorySearchLog()


def _team(users: FakeUsers, *, down: bool = False) -> TeamScope:
    """`gestor` responde pela Recepcao do Hotel 1, com Bruno e Carla."""

    units = FakeManagedUnits(down=down)
    units.give("gestor", "hotel-1", "recepcao")
    for user_id in ("gestor", "bruno", "carla"):
        users.put(user_id, "active", "hotel-1", "recepcao", name=user_id.title())
    return TeamScope(units, users)


def _search(
    uow: MemoryUnitOfWork,
    users: FakeUsers,
    photos: FakePhotoUrls,
    log: MemorySearchLog,
    team: TeamScope | None = None,
) -> SearchTasks:
    people = TaskPeople(users, photos, FakeJobTitles())
    return SearchTasks(
        uow,
        people,
        log,
        team=team or TeamScope(FakeManagedUnits(), users),
        time_zone=TIME_ZONE,
        now=lambda: NOW,
    )


def _store(uow: MemoryUnitOfWork, **changes: object) -> str:
    task = build_task(**changes)
    uow.tasks.rows[task.id] = task
    return task.id


def _run(search: SearchTasks, user_id: str, query: str, **kwargs: object):
    params: dict[str, object] = {
        "scope": SearchScope.MINE,
        "filters": SearchFilters(terms=tuple(query.split())),
        "page": 1,
        "page_size": 50,
        "access_token": "token",
        "correlation_id": "corr-1",
    }
    params.update(kwargs)
    return search(_principal(user_id), **params)  # type: ignore[arg-type]


def test_cenario_1_1_o_item_leva_bloco_e_as_duas_pessoas_com_foto(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, title="Trocar lâmpada")

    view = _run(_search(uow, users, photos, log), "ana", "lampada")

    (item,) = view.items
    assert item.box is SearchBox.SENT
    assert item.created_by is not None and item.created_by.name == "Ana"
    assert item.assignee is not None and item.assignee.name == "Bruno"
    assert item.assignee.photo_url == "https://arquivos.local/foto-bruno?assinatura=x"
    assert sorted(file_id for file_id, _ in photos.calls) == ["foto-ana", "foto-bruno"]


def test_sem_usuarios_os_itens_saem_sem_as_pessoas(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, title="Trocar lâmpada")
    users.down = True

    (item,) = _run(_search(uow, users, photos, log), "ana", "lampada").items

    assert (item.created_by, item.assignee) == (None, None)


def test_sem_arquivos_as_pessoas_saem_sem_a_foto(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, title="Trocar lâmpada")
    photos.down = True

    (item,) = _run(_search(uow, users, photos, log), "ana", "lampada").items

    assert item.assignee is not None and item.assignee.photo_url is None


def test_pagina_alem_da_ultima_devolve_a_ultima(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    for index in range(3):
        _store(uow, title=f"Lâmpada {index}")

    view = _run(_search(uow, users, photos, log), "ana", "lampada", page=9, page_size=2)

    assert (view.page, view.total_items, view.total_pages, len(view.items)) == (2, 3, 2, 1)


def test_nenhum_resultado_nao_consulta_usuarios(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    view = _run(_search(uow, users, photos, log), "ana", "lampada")

    assert (view.items, view.total_items, view.total_pages, view.page) == ((), 0, 0, 1)
    assert users.lookups == []


def test_cenario_2_4_equipe_traz_o_atribuido_a_ela_por_outra_pessoa(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    sent = _store(uow, title="Trocar lâmpada")
    _store(uow, title="Trocar lâmpada", created_by="bruno", assignee_id="bruno")
    _store(uow, title="Trocar lâmpada", created_by="bruno", assignee_id="ana")
    search = _search(uow, users, photos, log, _team(users))

    view = _run(search, "gestor", "lampada", scope=SearchScope.TEAM)

    assert [(item.task.id, item.box) for item in view.items] == [(sent, SearchBox.TEAM)]
    assert [(entry.scope, entry.results) for entry in log.entries] == [("team", 1)]
    # Em "Minhas", o gestor nao ve a tarefa da equipe que nao criou nem recebeu.
    assert _run(search, "gestor", "lampada").items == ()


def test_equipe_com_estrutura_fora_e_recusada_e_minhas_nao_depende_dela(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, title="Trocar lâmpada")
    search = _search(uow, users, photos, log, _team(users, down=True))

    with pytest.raises(DependencyUnavailableError):
        _run(search, "gestor", "lampada", scope=SearchScope.TEAM)
    assert log.entries == []
    assert len(_run(search, "ana", "lampada").items) == 1


def test_cenario_2_5_quem_nao_e_gestor_e_recusado_no_escopo_da_equipe(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, title="Trocar lâmpada")

    with pytest.raises(TeamNotManagerError):
        _run(_search(uow, users, photos, log), "ana", "lampada", scope=SearchScope.TEAM)
    assert log.entries == []


def test_d9_o_log_leva_o_alcance_os_filtros_e_o_total_sem_o_texto(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, title="Trocar lâmpada")

    _run(_search(uow, users, photos, log), "ana", "lampada")

    (entry,) = log.entries
    assert (entry.operation, entry.scope, entry.filters, entry.results) == (
        "searchTasks",
        "mine",
        ("q",),
        1,
    )
    assert entry.correlation_id == "corr-1"
    assert "lampada" not in repr(entry)


# `listSearchAssignees` (D7)


def _assignees(
    uow: MemoryUnitOfWork,
    users: FakeUsers,
    photos: FakePhotoUrls,
    log: MemorySearchLog,
    team: TeamScope | None = None,
    job_titles: FakeJobTitles | None = None,
) -> ListSearchAssignees:
    return ListSearchAssignees(
        uow,
        users,
        photos,
        job_titles or FakeJobTitles(),
        log,
        team=team or TeamScope(FakeManagedUnits(), users),
    )


def _list(use_case: ListSearchAssignees, user_id: str, **kwargs: object):
    params: dict[str, object] = {
        "scope": SearchScope.MINE,
        "search": None,
        "page": 1,
        "page_size": 50,
        "access_token": "token",
        "correlation_id": "corr-1",
    }
    params.update(kwargs)
    return use_case(_principal(user_id), **params)  # type: ignore[arg-type]


def test_cenario_3_2_so_quem_e_responsavel_do_que_a_pessoa_ve_ordenado_pelo_nome(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    users.put("diego", name="Diego")
    users.put("sem-nome")
    users.entries["sem-nome"] = replace(users.entries["sem-nome"], name=None)
    _store(uow, assignee_id="carla")
    _store(uow)
    _store(uow, assignee_id="ana")
    _store(uow, assignee_id="sem-nome")
    _store(uow, **RETURNED_BY_BRUNO)
    # Tarefa entre outras duas pessoas: o responsavel dela nao entra para "ana".
    _store(uow, created_by="bruno", assignee_id="diego")

    view = _list(_assignees(uow, users, photos, log), "ana")

    assert [item.name for item in view.items] == ["Ana", "Bruno", "Carla"]
    assert view.total_items == 3
    assert view.items[0].job_title_name is None
    assert view.items[0].photo_url == "https://arquivos.local/foto-ana?assinatura=x"


def test_trecho_do_nome_sem_acento_e_pagina(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    users.put("joao", name="João")
    users.put("joana", name="Joana")
    for assignee in ("joao", "joana", "bruno"):
        _store(uow, assignee_id=assignee)

    use_case = _assignees(uow, users, photos, log)
    view = _list(use_case, "ana", search="JOA", page=2, page_size=1)

    assert [item.name for item in view.items] == ["João"]
    assert (view.page, view.total_items, view.total_pages) == (2, 2, 2)
    # A foto sai so para a pagina.
    assert photos.calls == []
    assert log.entries[-1].filters == ("search",)


def test_sem_usuarios_a_lista_de_responsaveis_e_503(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow)
    users.down = True

    with pytest.raises(DependencyUnavailableError):
        _list(_assignees(uow, users, photos, log), "ana")


def test_sem_tarefa_visivel_a_lista_vem_vazia_sem_consultar_usuarios(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    view = _list(_assignees(uow, users, photos, log), "ana")

    assert (view.items, view.total_items) == ((), 0)
    assert users.lookups == []


def test_responsaveis_da_equipe_so_para_o_gestor(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    _store(uow, assignee_id="carla")
    _store(uow, created_by="bruno", assignee_id="bruno")
    _store(uow, created_by="bruno", assignee_id="ana")

    view = _list(
        _assignees(uow, users, photos, log, _team(users)), "gestor", scope=SearchScope.TEAM
    )

    assert [item.id for item in view.items] == ["carla"]
    with pytest.raises(TeamNotManagerError):
        _list(_assignees(uow, users, photos, log), "ana", scope=SearchScope.TEAM)


# Rotina de preenchimento (T006)


def test_preenchimento_em_lotes_e_idempotente(uow: MemoryUnitOfWork) -> None:
    for index in range(5):
        _store(uow, title=f"Tarefa {index}")

    report = BackfillSearchText(uow, batch_size=2).run()

    assert (report.filled, report.batches) == (5, 3)
    assert set(uow.tasks.search_texts.values()) == {f"tarefa {i}" for i in range(5)}
    assert BackfillSearchText(uow, batch_size=2).run().filled == 0


def test_o_cargo_sai_para_os_itens_da_pagina_e_some_sem_estrutura(
    uow: MemoryUnitOfWork, users: FakeUsers, photos: FakePhotoUrls, log: MemorySearchLog
) -> None:
    users.put("bruno", name="Bruno", job_title_id="cargo-1")
    _store(uow)
    job_titles = FakeJobTitles()

    view = _list(_assignees(uow, users, photos, log, job_titles=job_titles), "ana")
    assert view.items[0].job_title_name == "Cargo cargo-1"

    job_titles.down = True
    view = _list(_assignees(uow, users, photos, log, job_titles=job_titles), "ana")
    assert view.items[0].job_title_name is None
