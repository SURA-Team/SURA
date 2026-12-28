"""Nome, cargo e foto das pessoas da tarefa (SPEC-036, T020 e T080; D10, D17 e D23)."""

from __future__ import annotations

import pytest
from stubs import FakeJobTitles, FakePhotoUrls, FakeUsers

from tasks_api.application.ports.user_directory import DirectoryEntry
from tasks_api.application.task_people import TaskPeople, TaskPersonView


@pytest.fixture
def users() -> FakeUsers:
    fake = FakeUsers()
    fake.put("ana", property_id="p-1", name="Ana Souza", photo_file_id="f-ana")
    fake.put("bruno", property_id="p-1", name="Bruno Lima")
    fake.put("carla", "inactive", name="Carla Dias", photo_file_id="f-carla")
    return fake


@pytest.fixture
def photos() -> FakePhotoUrls:
    return FakePhotoUrls()


def _people(
    users: FakeUsers,
    photos: FakePhotoUrls,
    *ids: str,
    with_photos: bool = True,
    job_titles: FakeJobTitles | None = None,
) -> dict[str, TaskPersonView]:
    return TaskPeople(users, photos, job_titles or FakeJobTitles())(
        ids,
        with_photos=with_photos,
        with_job_titles=job_titles is not None,
        access_token="tok",
        correlation_id="c-1",
    )


def test_uma_chamada_com_as_pessoas_distintas_e_as_fotos(
    users: FakeUsers, photos: FakePhotoUrls
) -> None:
    people = _people(users, photos, "ana", "bruno", "ana")

    assert people == {
        "ana": TaskPersonView("ana", "Ana Souza", "https://arquivos.local/f-ana?assinatura=x"),
        "bruno": TaskPersonView("bruno", "Bruno Lima"),
    }
    assert users.lookups == [["ana", "bruno"]]
    # A foto sai com o access token de quem pede, uma por pessoa com foto.
    assert photos.calls == [("f-ana", "tok")]


def test_quem_esta_inativo_ainda_aparece(users: FakeUsers, photos: FakePhotoUrls) -> None:
    assert _people(users, photos, "carla")["carla"].name == "Carla Dias"


def test_sem_pedir_foto_nao_toca_em_arquivos(users: FakeUsers, photos: FakePhotoUrls) -> None:
    people = _people(users, photos, "ana", with_photos=False)

    assert people == {"ana": TaskPersonView("ana", "Ana Souza")}
    assert photos.calls == []


def test_usuarios_indisponivel_devolve_vazio(users: FakeUsers, photos: FakePhotoUrls) -> None:
    users.down = True

    assert _people(users, photos, "ana", "bruno") == {}
    assert photos.calls == []


def test_arquivos_indisponivel_tira_so_a_foto(users: FakeUsers, photos: FakePhotoUrls) -> None:
    photos.down = True

    assert _people(users, photos, "ana") == {"ana": TaskPersonView("ana", "Ana Souza")}


def test_arquivo_sem_conteudo_tira_so_a_foto(users: FakeUsers, photos: FakePhotoUrls) -> None:
    photos.missing.add("f-ana")

    assert _people(users, photos, "ana")["ana"].photo_url is None


def test_sem_cadastro_ou_sem_nome_fica_de_fora(users: FakeUsers, photos: FakePhotoUrls) -> None:
    users.entries["davi"] = DirectoryEntry(id="davi", status="active", photo_file_id="f-davi")

    assert _people(users, photos, "sumido", "davi") == {}
    assert photos.calls == []


def test_sem_ninguem_nao_consulta_usuarios(users: FakeUsers, photos: FakePhotoUrls) -> None:
    assert _people(users, photos) == {}
    assert users.lookups == []


def test_o_cargo_sai_numa_chamada_so_quando_pedido(
    users: FakeUsers, photos: FakePhotoUrls
) -> None:
    users.put("ana", name="Ana Souza", job_title_id="c-1")
    users.put("davi", name="Davi Reis", job_title_id="c-1")
    job_titles = FakeJobTitles()

    people = _people(users, photos, "ana", "davi", "bruno", job_titles=job_titles)

    assert {i: person.job_title_name for i, person in people.items()} == {
        "ana": "Cargo c-1",
        "davi": "Cargo c-1",
        "bruno": None,
    }
    assert job_titles.lookups == [["c-1"]]
    assert _people(users, photos, "ana")["ana"].job_title_name is None


def test_estrutura_indisponivel_tira_so_o_cargo(users: FakeUsers, photos: FakePhotoUrls) -> None:
    users.put("ana", name="Ana Souza", photo_file_id="f-ana", job_title_id="c-1")

    people = _people(users, photos, "ana", job_titles=FakeJobTitles(down=True))

    assert people == {
        "ana": TaskPersonView("ana", "Ana Souza", "https://arquivos.local/f-ana?assinatura=x")
    }
