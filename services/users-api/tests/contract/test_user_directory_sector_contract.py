"""Filtro `sectorId` de `listUserDirectory` (SPEC-038, T006; D3; ADR-061).

O Servico de Gerenciamento de Tarefas monta a equipe do gestor com `propertyId` e os setores
das unidades dele, numa chamada por propriedade. Sem `sectorId`, a operacao responde como
antes; `sectorId` sem `propertyId` e recusado.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import get_chat_directory
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_chat_directory import PostgresChatDirectory
from users_api.main import app

PATH = "/api/v1/users/directory"

# (id, situacao, nome, propriedade, setor)
USERS = [
    ("user-ana", "active", "Ana", "property-1", "sector-reception"),
    ("user-bia", "active", "Bia", "property-1", "sector-housekeeping"),
    ("user-caio", "active", "Caio", "property-1", "sector-kitchen"),
    ("user-dani", "active", "Dani", "property-2", "sector-reception"),
    ("user-edu", "inactive", "Edu", "property-1", "sector-reception"),
]


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        for user_id, status, name, property_id, sector_id in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=name,
                    last_name="Lima",
                )
            )
            session.flush()
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id="job-1",
                )
            )
    app.dependency_overrides[get_chat_directory] = lambda: PostgresChatDirectory(factory)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _ids(client: TestClient, params: Any) -> list[str]:
    response = client.get(PATH, params=params)
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]["items"]]


def test_um_setor_traz_so_os_ativos_daquele_setor_na_propriedade(client: TestClient) -> None:
    params = {"propertyId": "property-1", "sectorId": "sector-reception"}

    assert _ids(client, params) == ["user-ana"]


def test_setores_repetidos_somam(client: TestClient) -> None:
    params = [
        ("propertyId", "property-1"),
        ("sectorId", "sector-reception"),
        ("sectorId", "sector-housekeeping"),
    ]

    assert _ids(client, params) == ["user-ana", "user-bia"]


def test_sem_sector_id_a_operacao_responde_como_antes(client: TestClient) -> None:
    assert _ids(client, {"propertyId": "property-1"}) == ["user-ana", "user-bia", "user-caio"]


def test_setor_sem_ninguem_devolve_a_lista_vazia(client: TestClient) -> None:
    assert _ids(client, {"propertyId": "property-2", "sectorId": "sector-kitchen"}) == []


def _refused(client: TestClient, params: Any) -> dict[str, Any]:
    response = client.get(PATH, params=params)
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    return response.json()["error"]["details"]


def test_sector_id_sem_property_id_e_recusado(client: TestClient) -> None:
    assert _refused(client, {"sectorId": "sector-reception"})["field"] == "propertyId"


@pytest.mark.parametrize(
    "params",
    [
        [("propertyId", "property-1"), ("sectorId", "")],
        [("propertyId", "property-1")] + [("sectorId", f"s-{index}") for index in range(51)],
        [("propertyId", "property-1"), ("propertyId", "property-2"), ("sectorId", "s")],
        [("propertyId", "property-1"), ("sectorId", "x" * 65)],
    ],
    ids=["vazio", "mais-de-50", "propertyId-repetido", "sectorId-com-65"],
)
def test_parametros_fora_do_formato_sao_recusados_sem_ecoar(
    client: TestClient, params: Any
) -> None:
    details = _refused(client, params)

    assert details["field"] in {"sectorId", "propertyId"}
    assert "x" * 65 not in str(details)
