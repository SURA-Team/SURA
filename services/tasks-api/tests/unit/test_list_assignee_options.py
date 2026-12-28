"""Caso de uso `ListAssigneeOptions` com os dubles de Usuarios, cargos e fotos (T057; D5)."""

from __future__ import annotations

import pytest
from stubs import FakeJobTitles, FakePhotoUrls, FakeUsers

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.list_assignee_options import ListAssigneeOptions
from tasks_api.domain.permissions import Principal


@pytest.fixture
def users() -> FakeUsers:
    fake = FakeUsers()
    fake.put("u-1", property_id="p-1", name="Carla Dias")
    fake.put("u-2", property_id="p-1", name="Ana Souza", photo_file_id="f-2", job_title_id="j-1")
    fake.put("u-3", property_id="p-1", name="Bruno Lima", job_title_id="j-2")
    fake.put("u-4", property_id="p-2", name="Ana Outra")
    fake.put("u-5", status="inactive", property_id="p-1", name="Ana Inativa")
    fake.put("u-sem-vinculo", name="Davi Neto")
    return fake


@pytest.fixture
def job_titles() -> FakeJobTitles:
    return FakeJobTitles()


@pytest.fixture
def photos() -> FakePhotoUrls:
    return FakePhotoUrls()


@pytest.fixture
def list_options(
    users: FakeUsers, job_titles: FakeJobTitles, photos: FakePhotoUrls
) -> ListAssigneeOptions:
    return ListAssigneeOptions(users, job_titles, photos)


def _call(use_case: ListAssigneeOptions, user_id: str = "u-1", **kwargs: object):
    params: dict[str, object] = {
        "search": None,
        "page": 1,
        "page_size": 50,
        "access_token": "tok",
        "correlation_id": "c-1",
    }
    params.update(kwargs)
    return use_case(Principal(user_id=user_id, permissions=()), **params)  # type: ignore[arg-type]


def test_lista_os_ativos_da_propriedade_sem_quem_pede(list_options: ListAssigneeOptions) -> None:
    page = _call(list_options)

    assert [item.id for item in page.items] == ["u-2", "u-3"]
    ana, bruno = page.items
    assert (ana.name, ana.job_title_name) == ("Ana Souza", "Cargo j-1")
    assert ana.photo_url == "https://arquivos.local/f-2?assinatura=x"
    assert (bruno.job_title_name, bruno.photo_url) == ("Cargo j-2", None)
    # Quem pede saiu da pagina e do total.
    assert (page.total_items, page.total_pages) == (2, 1)


def test_colega_da_ultima_pagina_nao_some_quando_quem_pede_sai_da_primeira(
    job_titles: FakeJobTitles, photos: FakePhotoUrls
) -> None:
    # Revisao do PR #177, bloqueio 1: quem pede e mais 50 colegas, paginas de 50.
    fake = FakeUsers()
    fake.put("u-0", property_id="p-9", name="Aaa Quem Pede")
    for n in range(1, 51):
        fake.put(f"c-{n:02d}", property_id="p-9", name=f"Colega {n:02d}")
    use_case = ListAssigneeOptions(fake, job_titles, photos)

    first = _call(use_case, user_id="u-0", page=1, page_size=50)
    second = _call(use_case, user_id="u-0", page=2, page_size=50)

    assert len(first.items) == 49
    assert (first.total_items, first.total_pages) == (50, 2)
    assert [item.id for item in second.items] == ["c-50"]
    assert second.total_pages == 2
    ids = {item.id for item in first.items} | {item.id for item in second.items}
    assert len(ids) == 50


def test_repassa_a_busca_e_a_pagina(list_options: ListAssigneeOptions, users: FakeUsers) -> None:
    page = _call(list_options, search="bruno")

    assert [item.id for item in page.items] == ["u-3"]
    assert users.listings == ["p-1"]


def test_sem_vinculo_oficial_devolve_lista_vazia_sem_listar(
    list_options: ListAssigneeOptions, users: FakeUsers
) -> None:
    page = _call(list_options, user_id="u-sem-vinculo")

    assert (page.items, page.total_items, page.total_pages) == ((), 0, 0)
    assert users.listings == []


def test_propriedade_sem_colegas_devolve_lista_vazia(
    list_options: ListAssigneeOptions, users: FakeUsers
) -> None:
    page = _call(list_options, user_id="u-4")

    assert (page.items, page.total_items) == ((), 0)


def test_estrutura_indisponivel_tira_so_o_cargo(
    list_options: ListAssigneeOptions, job_titles: FakeJobTitles
) -> None:
    job_titles.down = True

    page = _call(list_options)

    assert [item.job_title_name for item in page.items] == [None, None]
    assert page.items[0].photo_url is not None


def test_arquivos_indisponivel_tira_so_a_foto(
    list_options: ListAssigneeOptions, photos: FakePhotoUrls
) -> None:
    photos.down = True

    page = _call(list_options)

    assert [item.photo_url for item in page.items] == [None, None]
    assert page.items[0].job_title_name == "Cargo j-1"


def test_usuarios_indisponivel_propaga(
    list_options: ListAssigneeOptions, users: FakeUsers
) -> None:
    users.down = True

    with pytest.raises(DependencyUnavailableError):
        _call(list_options)


def test_cargos_saem_numa_chamada_so(
    list_options: ListAssigneeOptions, job_titles: FakeJobTitles
) -> None:
    _call(list_options)

    assert job_titles.lookups == [["j-1", "j-2"]]
