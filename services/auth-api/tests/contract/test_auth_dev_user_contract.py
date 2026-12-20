from __future__ import annotations

from uuid import uuid4

import pytest

pytest.importorskip("fastapi.testclient")

from fastapi.testclient import TestClient

from auth_api.api import dependencies
from auth_api.application.ports.authorization import UserAuthorization
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.main import app


def test_auth_fluxo_completo_com_usuario_dev_seedado_por_env(monkeypatch) -> None:
    email = f"admin-{uuid4().hex}@sura.local"
    password = "Admin@123456"

    _configure_dev_user_env(monkeypatch, email=email, password=password)

    try:
        with TestClient(app) as client:
            login_response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": email.upper(),
                    "password": password,
                    "deviceIdentifier": "dispositivo-teste",
                },
            )

            assert login_response.status_code == 200
            assert password not in login_response.text
            assert "password_hash" not in login_response.text.lower()

            login_data = login_response.json()["data"]

            assert login_data["accessToken"]
            assert login_data["refreshToken"]
            assert login_data["user"]["id"] == "dev-admin"
            assert login_data["user"]["email"] == email

            me_response = client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {login_data['accessToken']}"},
            )

            assert me_response.status_code == 200
            assert me_response.json()["data"]["user"]["roles"] == ["admin", "operador"]

            refresh_response = client.post(
                "/api/v1/auth/refresh",
                json={"refreshToken": login_data["refreshToken"]},
            )

            assert refresh_response.status_code == 200

            refresh_data = refresh_response.json()["data"]

            assert refresh_data["accessToken"]
            assert refresh_data["refreshToken"]
            assert refresh_data["refreshToken"] != login_data["refreshToken"]

            me_after_refresh_response = client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {refresh_data['accessToken']}"},
            )

            assert me_after_refresh_response.status_code == 200
            assert me_after_refresh_response.json()["data"]["user"]["roles"] == [
                "admin",
                "operador",
            ]

            # A confirmacao explicita de atividade foi descontinuada (TASK-AUTH-015).
            confirm_response = client.post(
                "/api/v1/auth/session/confirm-activity",
                json={"RefreshToken": refresh_data["refreshToken"]},
            )

            assert confirm_response.status_code == 404

            logout_response = client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {refresh_data['accessToken']}"},
            )

            assert logout_response.status_code == 200

            me_after_logout_response = client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {refresh_data['accessToken']}"},
            )

            assert me_after_logout_response.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_auth_login_dev_user_desabilitado_continua_sem_usuario_runtime(monkeypatch) -> None:
    email = f"disabled-{uuid4().hex}@sura.local"

    monkeypatch.setenv("RATE_LIMIT_BACKEND", "memory")
    monkeypatch.setenv("AUTH_DEV_USER_ENABLED", "false")
    monkeypatch.setenv("AUTH_DEV_USER_ID", "dev-admin")
    monkeypatch.setenv("AUTH_DEV_USER_PASSWORD", "Admin@123456")
    # O usuario existe no Servico de Usuarios, mas sem credencial na Auth API.
    _use_user_directory(monkeypatch, UserIdentity("dev-admin", email, "active"))

    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": email,
                    "password": "Admin@123456",
                    "deviceIdentifier": "dispositivo-teste",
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
    monkeypatch.setenv("AUTH_DEV_USER_PASSWORD", password)
    # Os perfis locais diferem dos do Servico de Usuarios: o token traz os do servico.
    monkeypatch.setenv("AUTH_DEV_USER_ROLES", "admin")
    _use_user_directory(
        monkeypatch,
        UserIdentity("dev-admin", email, "active"),
        UserAuthorization("dev-admin", roles=("admin", "operador"), permissions=()),
    )


def _use_user_directory(
    monkeypatch,
    identity: UserIdentity,
    authorization: UserAuthorization | None = None,
) -> None:
    """Identidade e perfis vem do Servico de Usuarios, aqui em memoria (TASK-AUTH-030, TASK-AUTH-018)."""

    directory = InMemoryUserDirectory(
        [identity],
        [authorization] if authorization is not None else (),
    )
    monkeypatch.setenv("AUTHORIZATION_CACHE_BACKEND", "memory")
    # A montagem tambem entrega o token de servico da propria Auth API (TASK-USER-034).
    monkeypatch.setattr(
        dependencies, "build_users_api_user_directory", lambda settings, **_: directory
    )
    monkeypatch.setattr(dependencies, "_user_repository", None)
    monkeypatch.setattr(dependencies, "_authorization_service", None)
