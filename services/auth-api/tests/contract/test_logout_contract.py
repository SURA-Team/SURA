"""Testes de contrato HTTP do endpoint de logout."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi.testclient")

from fastapi.testclient import TestClient

from auth_api.api.dependencies import get_logout_service
from auth_api.application.logout_service import LOGOUT_FAILED_CODE, LOGOUT_FAILED_MESSAGE
from auth_api.main import app
from sura_common.responses import build_error_response, build_success_response


class FakeLogoutService:
    """Fake simples para isolar o contrato HTTP do caso de uso."""

    def __init__(self, response: dict[str, object]) -> None:
        self.response = response
        self.refresh_tokens: list[str] = []

    def logout(self, refresh_token: str) -> dict[str, object]:
        self.refresh_tokens.append(refresh_token)
        return self.response


@pytest.fixture(autouse=True)
def clear_dependency_overrides() -> None:
    yield
    app.dependency_overrides.clear()


def test_logout_endpoint_returns_success_envelope() -> None:
    fake_service = FakeLogoutService(
        build_success_response({"message": "Logout realizado com sucesso."})
    )
    app.dependency_overrides[get_logout_service] = lambda: fake_service
    client = TestClient(app)

    response = client.post(
        "/auth/logout",
        json={"refresh_token": "valid-refresh-token"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "message": "Logout realizado com sucesso.",
        },
    }
    assert fake_service.refresh_tokens == ["valid-refresh-token"]


def test_logout_endpoint_returns_401_with_error_envelope_when_logout_fails() -> None:
    fake_service = FakeLogoutService(
        build_error_response(
            code=LOGOUT_FAILED_CODE,
            message=LOGOUT_FAILED_MESSAGE,
        )
    )
    app.dependency_overrides[get_logout_service] = lambda: fake_service
    client = TestClient(app)

    response = client.post(
        "/auth/logout",
        json={"refresh_token": "invalid-refresh-token"},
    )

    assert response.status_code == 401
    assert response.json() == {
        "success": False,
        "error": {
            "code": LOGOUT_FAILED_CODE,
            "message": LOGOUT_FAILED_MESSAGE,
            "details": {},
        },
    }
    assert fake_service.refresh_tokens == ["invalid-refresh-token"]
