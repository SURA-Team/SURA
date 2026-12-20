from __future__ import annotations

from fastapi.testclient import TestClient

from files_api.main import app


def test_health_retorna_envelope_de_sucesso() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"service": "files-api", "status": "ok"},
    }
