"""Conferencia de token e permissao nas rotas (SPEC-035, T020; D3, ADR-019, RN-AUTH-28/29).

A SPEC-036 (T022) acrescenta `tasks.tasks.update` e a leitura do `If-Match`.
"""

from __future__ import annotations

from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from tasks_api.api.dependencies import (
    IfMatchDep,
    get_audit_trail,
    get_permission_resolver,
    require_permission,
)
from tasks_api.api.errors import register_error_handlers
from tasks_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from tasks_api.domain.audit import AuditAction, AuditCategory
from tasks_api.domain.permissions import (
    TASKS_CREATE,
    TASKS_READ,
    TASKS_UPDATE,
    GrantedPermission,
    Principal,
)
from tasks_api.infrastructure.audit import InMemoryAuditTrail

TOKEN = "token-do-usuario"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


class FakeResolver:
    def __init__(self, outcome: Principal | Exception) -> None:
        self.outcome = outcome
        self.tokens: list[str] = []

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        self.tokens.append(access_token)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def _client(outcome: Principal | Exception) -> tuple[TestClient, FakeResolver, InMemoryAuditTrail]:
    app = FastAPI()
    register_error_handlers(app)

    @app.post("/api/v1/tasks")
    def create(
        principal: Annotated[Principal, Depends(require_permission(TASKS_CREATE))],
    ) -> dict[str, str | None]:
        return {"userId": principal.user_id}

    @app.put("/api/v1/tasks/{taskId}/status")
    def change(
        principal: Annotated[Principal, Depends(require_permission(TASKS_UPDATE))],
        expected_version: IfMatchDep,
    ) -> dict[str, int | None]:
        return {"expectedVersion": expected_version}

    resolver = FakeResolver(outcome)
    trail = InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    app.dependency_overrides[get_audit_trail] = lambda: trail
    return TestClient(app), resolver, trail


def _principal(*codes: str, user_id: str | None = "u-1") -> Principal:
    return Principal(user_id, tuple(GrantedPermission(code) for code in codes))


def test_com_a_permissao_a_rota_recebe_o_usuario() -> None:
    client, resolver, trail = _client(_principal(TASKS_CREATE))

    response = client.post("/api/v1/tasks", headers=AUTH)

    assert response.status_code == 200
    assert response.json() == {"userId": "u-1"}
    assert resolver.tokens == [TOKEN]
    assert trail.list_events() == []


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer "}])
def test_sem_token_da_401_sem_consultar_a_auth_api(headers: dict[str, str]) -> None:
    client, resolver, trail = _client(_principal(TASKS_CREATE))

    response = client.post("/api/v1/tasks", headers=headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert resolver.tokens == []
    [event] = trail.list_events()
    assert event.action is AuditAction.ACCESS_TOKEN_VALIDATION_FAILED
    assert event.category is AuditCategory.SECURITY


def test_token_recusado_pela_auth_api_da_401() -> None:
    client, _, trail = _client(AccessTokenRejectedError())

    response = client.post("/api/v1/tasks", headers=AUTH)

    assert response.status_code == 401
    assert [event.action for event in trail.list_events()] == [
        AuditAction.ACCESS_TOKEN_VALIDATION_FAILED
    ]


def test_token_sem_sub_da_401() -> None:
    client, _, _ = _client(_principal(TASKS_CREATE, user_id=None))

    assert client.post("/api/v1/tasks", headers=AUTH).status_code == 401


def test_sem_a_permissao_da_403_com_a_permissao_exigida() -> None:
    client, _, trail = _client(_principal("tasks.tasks.read"))

    response = client.post("/api/v1/tasks", headers=AUTH)

    assert response.status_code == 403
    assert response.json()["error"] == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "tasks.tasks.create"},
    }
    [event] = trail.list_events()
    assert event.action is AuditAction.ACCESS_FORBIDDEN
    assert event.user_id == "u-1"
    assert event.metadata["requiredPermission"] == "tasks.tasks.create"
    assert TOKEN not in str(event)


def test_permissao_com_escopo_nao_autoriza() -> None:
    client, _, _ = _client(Principal("u-1", (GrantedPermission(TASKS_CREATE, "property"),)))

    assert client.post("/api/v1/tasks", headers=AUTH).status_code == 403


def test_sessao_restrita_da_403_sem_auditoria() -> None:
    client, _, trail = _client(PasswordChangeRequiredError())

    response = client.post("/api/v1/tasks", headers=AUTH)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"
    assert trail.list_events() == []


def test_auth_api_indisponivel_da_503() -> None:
    client, _, _ = _client(PermissionResolutionUnavailableError())

    response = client.post("/api/v1/tasks", headers=AUTH)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


# Alteracoes (SPEC-036, T022)


def test_alterar_exige_tasks_update() -> None:
    client, _, _ = _client(_principal(TASKS_CREATE, TASKS_READ))

    response = client.put("/api/v1/tasks/t-1/status", headers=AUTH)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": "tasks.tasks.update"}


@pytest.mark.parametrize(
    ("if_match", "expected"),
    [(None, None), ('"v3"', 3), ("qualquer", 0)],
)
def test_if_match_chega_como_versao_e_a_ausencia_nao_da_400(
    if_match: str | None, expected: int | None
) -> None:
    client, _, _ = _client(_principal(TASKS_UPDATE))
    headers = AUTH if if_match is None else {**AUTH, "If-Match": if_match}

    response = client.put("/api/v1/tasks/t-1/status", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"expectedVersion": expected}
