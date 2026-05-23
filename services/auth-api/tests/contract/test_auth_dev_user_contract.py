from __future__ import annotations

from uuid import uuid4

import pytest

pytest.importorskip("fastapi.testclient")

from fastapi.testclient import TestClient

from auth_api.main import app


def test_auth_fluxo_completo_com_usuario_dev_seedado_por_env(monkeypatch) -> None:
    email = f"admin-{uuid4().hex}@sura.local"
    password = "Admin@123456"

    _configure_dev_user_env(monkeypatch, email=email, password=password)

    try:
        with TestClient(app) as client:
            login_response = client.post(
                "/auth/login",
                json={
                    "Email": email.upper(),
                    "Password": password,
                },
            )

            assert login_response.status_code == 200
            assert password not in login_response.text
            assert "password_hash" not in login_response.text.lower()

            login_data = login_response.json()["data"]

            assert login_data["AccessToken"]
            assert login_data["RefreshToken"]
            assert login_data["User"]["Id"] == "dev-admin"
            assert login_data["User"]["Email"] == email

            me_response = client.get(
                "/auth/me",
                headers={"Authorization": f"Bearer {login_data['AccessToken']}"},
            )

            assert me_response.status_code == 200
            assert me_response.json()["data"]["User"]["Roles"] == ["admin", "operador"]

            refresh_response = client.post(
                "/auth/refresh",
                json={"RefreshToken": login_data["RefreshToken"]},
            )

            assert refresh_response.status_code == 200

            refresh_data = refresh_response.json()["data"]

            assert refresh_data["AccessToken"]
            assert refresh_data["RefreshToken"]
            assert refresh_data["RefreshToken"] != login_data["RefreshToken"]

            me_after_refresh_response = client.get(
                "/auth/me",
                headers={"Authorization": f"Bearer {refresh_data['AccessToken']}"},
            )

            assert me_after_refresh_response.status_code == 200
            assert me_after_refresh_response.json()["data"]["User"]["Roles"] == [
                "admin",
                "operador",
            ]

            confirm_response = client.post(
                "/auth/session/confirm-activity",
                json={"RefreshToken": refresh_data["RefreshToken"]},
            )

            assert confirm_response.status_code == 200
            assert "AccessToken" not in confirm_response.text
            assert "RefreshToken" not in confirm_response.text

            logout_response = client.post(
                "/auth/logout",
                headers={"Authorization": f"Bearer {refresh_data['AccessToken']}"},
            )

            assert logout_response.status_code == 200

            me_after_logout_response = client.get(
                "/auth/me",
                headers={"Authorization": f"Bearer {refresh_data['AccessToken']}"},
            )

            assert me_after_logout_response.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_auth_login_dev_user_desabilitado_continua_sem_usuario_runtime(monkeypatch) -> None:
    email = f"disabled-{uuid4().hex}@sura.local"

    monkeypatch.setenv("RATE_LIMIT_BACKEND", "memory")
    monkeypatch.setenv("AUTH_DEV_USER_ENABLED", "false")
    monkeypatch.setenv("AUTH_DEV_USER_EMAIL", email)
    monkeypatch.setenv("AUTH_DEV_USER_PASSWORD", "Admin@123456")

    try:
        with TestClient(app) as client:
            response = client.post(
                "/auth/login",
                json={
                    "Email": email,
                    "Password": "Admin@123456",
                },
            )

            assert response.status_code == 401
            assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"
    finally:
        app.dependency_overrides.clear()


def _configure_dev_user_env(monkeypatch, *, email: str, password: str) -> None:
    monkeypatch.setenv("RATE_LIMIT_BACKEND", "memory")
    monkeypatch.setenv("AUTH_DEV_USER_ENABLED", "true")
    monkeypatch.setenv("AUTH_DEV_USER_ID", "dev-admin")
    monkeypatch.setenv("AUTH_DEV_USER_EMAIL", email)
    monkeypatch.setenv("AUTH_DEV_USER_PASSWORD", password)
    monkeypatch.setenv("AUTH_DEV_USER_ROLES", "admin,operador")
    monkeypatch.setenv("AUTH_DEV_USER_STATUS", "ACTIVE")
