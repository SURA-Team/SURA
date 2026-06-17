from __future__ import annotations


def _collect_paths(routes) -> set[str]:
    paths: set[str] = set()

    for route in routes:
        path = getattr(route, "path", None)

        if isinstance(path, str):
            paths.add(path)

        nested_routes = getattr(route, "routes", None)

        if nested_routes:
            paths.update(_collect_paths(nested_routes))

    return paths


def test_auth_login_valido_retorna_contrato_pascal_case(auth_http_context) -> None:
    data = auth_http_context.login()

    assert data["AccessToken"]
    assert data["RefreshToken"]
    assert data["TokenType"] == "Bearer"
    assert data["ExpiresIn"] == 900
    assert data["RefreshExpiresIn"] == 86400
    assert data["SessionExpiresAt"]
    assert data["SessionExpiresIn"] == 3600
    assert data["ActivityPromptAfter"] == 2700
    assert data["RequiresActivityConfirmation"] is False
    assert data["User"]["Id"] == auth_http_context.User.user_id
    assert data["User"]["Email"] == auth_http_context.User.email


def test_auth_login_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/auth/login",
        json={
            "Email": "nao-existe@example.com",
            "Password": "senha-segura",
        },
    )

    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_auth_login_sem_campos_obrigatorios_retorna_validacao(auth_http_context) -> None:
    response = auth_http_context.Client.post("/auth/login", json={"Email": auth_http_context.User.email})

    assert response.status_code == 422


def test_auth_routes_estao_registradas_e_health_continua_funcionando(auth_http_context) -> None:
    paths = _collect_paths(auth_http_context.Client.app.routes)
    health_response = auth_http_context.Client.get("/health")

    assert "/health" in paths
    assert "/auth/login" in paths
    assert "/auth/password/forgot" in paths
    assert "/auth/refresh" in paths
    assert "/auth/me" in paths
    assert "/auth/logout" in paths
    assert "/auth/session/confirm-activity" in paths
    assert health_response.status_code == 200
