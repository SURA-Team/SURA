from __future__ import annotations

import pytest

pytest.importorskip("fastapi.testclient")

from fastapi.testclient import TestClient

from auth_api.main import app


def test_health_endpoint_retorna_envelope_padronizado() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "service": "auth-api",
            "status": "ok",
        },
    }
