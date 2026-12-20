"""Contrato de `getUserOfficialLink` (`GET /users/{id}/official-link`, SPEC-020)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from scope_support import seed_scope_users
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import get_official_link_repository
from users_api.infrastructure.database import (
    Base,
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.main import app

URL = "/api/v1/users/{}/official-link"


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    seed_scope_users(factory)
    with factory.begin() as session:
        # Administrador inicial: ativo e sem vinculo oficial (ADR-030).
        session.add(UserModel(id="admin-1", email="admin@exemplo.com", status="active"))

    app.dependency_overrides[get_official_link_repository] = (
        lambda: PostgresOfficialLinkRepository(factory)
    )
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_DevolveOsIdentificadoresDoVinculoOficial(client: TestClient) -> None:
    response = client.get(URL.format("user-p1-recepcao"))

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "id": "user-p1-recepcao",
            "officialLink": {
                "propertyId": "property-1",
                "sectorId": "sector-reception",
                "jobTitleId": "jt-recepcionista",
            },
        },
    }


def test_UsuarioSemVinculoVoltaSemOfficialLink(client: TestClient) -> None:
    response = client.get(URL.format("admin-1"))

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"id": "admin-1"}}


def test_InativoVoltaSemVinculoMesmoComOsIdsGuardados(client: TestClient) -> None:
    # A inativacao encerra o vinculo (RN-USER-82).
    response = client.get(URL.format("user-inativo"))

    assert response.status_code == 200
    assert response.json()["data"] == {"id": "user-inativo"}


def test_UsuarioInexistenteRetornaUserNotFound(client: TestClient) -> None:
    response = client.get(URL.format("nao-existe"))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


def test_NaoExigeTokenDeUsuario(client: TestClient) -> None:
    # O chamador e Estrutura Organizacional, com o token de servico do ADR-031 (fora de
    # `local` e `test`); a operacao nao confere permissao de usuario.
    response = client.get(URL.format("user-p1-cozinha"))

    assert response.status_code == 200


def test_ParametroDesconhecidoRetornaValidationError(client: TestClient) -> None:
    response = client.get(URL.format("user-p1-cozinha"), params={"x": "1"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
