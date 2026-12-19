"""Saude do notifications-api, correlacao e envelope de erro (SPEC-040, T005).

No modelo de `tasks-api/tests/contract/test_health_contract.py`.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from notifications_api.main import API_PREFIX, app


def test_prefixo_das_rotas_e_o_do_contrato() -> None:
    assert API_PREFIX == "/api/v1"


def test_health_retorna_envelope_de_sucesso() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"service": "notifications-api", "status": "ok"},
    }


def test_correlacao_recebida_volta_na_resposta() -> None:
    correlation_id = "4f1c2b8e-3d6a-4c1f-9e2b-7a5d8c0e1f23"

    response = TestClient(app).get("/health", headers={"X-Correlation-ID": correlation_id})

    assert response.headers["X-Correlation-ID"] == correlation_id


def test_sem_correlacao_um_identificador_e_gerado() -> None:
    response = TestClient(app).get("/health")

    assert response.headers["X-Correlation-ID"]


def test_rota_inexistente_usa_o_envelope_de_erro() -> None:
    response = TestClient(app).get("/api/v1/inexistente")

    assert response.status_code == 404
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_metodo_errado_usa_o_envelope_de_erro() -> None:
    response = TestClient(app).post("/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_json_invalido_e_400_sem_ecoar_a_entrada() -> None:
    # ADR-011: 400 no envelope, e nunca 422; o corpo recebido nao volta.
    response = TestClient(app).post(
        "/api/v1/notifications/events",
        content=b'{"events": [segredo',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "segredo" not in response.text
