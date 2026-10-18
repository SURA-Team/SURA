"""findUserIdentityByEmail e getUserIdentity do contrato de Usuarios (TASK-USER-001)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

NOT_FOUND = {
    "success": False,
    "error": {"code": "USER_NOT_FOUND", "message": "Usuário não encontrado.", "details": {}},
}


def _validation_error(field: str) -> dict:
    return {
        "success": False,
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Um ou mais campos são inválidos.",
            "details": {"field": field},
        },
    }


def test_consulta_por_email_devolve_somente_identificador_email_e_situacao(client: TestClient) -> None:
    response = client.get("/api/v1/users/identity", params={"email": "adriana.almeida@exemplo.com"})

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"id": "user-1", "email": "adriana.almeida@exemplo.com", "status": "active"},
    }


def test_consulta_por_identificador_devolve_tambem_usuario_inativo(client: TestClient) -> None:
    response = client.get("/api/v1/users/user-2/identity")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"id": "user-2", "email": "bruno.carvalho@exemplo.com", "status": "inactive"},
    }


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("/api/v1/users/identity", {"email": "ninguem@exemplo.com"}),
        # A comparacao do e-mail e exata: o consumidor envia em minusculas.
        ("/api/v1/users/identity", {"email": "Adriana.Almeida@exemplo.com"}),
        ("/api/v1/users/user-999/identity", None),
    ],
)
def test_usuario_inexistente_devolve_user_not_found(client: TestClient, path: str, params) -> None:
    response = client.get(path, params=params)

    assert response.status_code == 404
    assert response.json() == NOT_FOUND


@pytest.mark.parametrize(
    ("path", "params", "field"),
    [
        ("/api/v1/users/identity", None, "email"),
        ("/api/v1/users/identity", {"email": "nao-e-email"}, "email"),
        ("/api/v1/users/identity", {"email": f"{'a' * 250}@exemplo.com"}, "email"),
        ("/api/v1/users/identity", {"email": "adriana.almeida@exemplo.com", "nome": "x"}, "nome"),
        ("/api/v1/users/user-1/identity", {"expand": "perfil"}, "expand"),
        (f"/api/v1/users/{'u' * 65}/identity", None, "id"),
    ],
)
def test_parametro_invalido_ou_desconhecido_devolve_400(
    client: TestClient,
    path: str,
    params,
    field: str,
) -> None:
    response = client.get(path, params=params)

    assert response.status_code == 400
    assert response.json() == _validation_error(field)
    assert "nao-e-email" not in response.text


def test_parametro_repetido_devolve_400(client: TestClient) -> None:
    response = client.get(
        "/api/v1/users/identity",
        params=[("email", "adriana.almeida@exemplo.com"), ("email", "bruno.carvalho@exemplo.com")],
    )

    assert response.status_code == 400
    assert response.json() == _validation_error("email")
    assert "adriana" not in response.text
