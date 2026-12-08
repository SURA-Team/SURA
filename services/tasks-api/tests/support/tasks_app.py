"""App do tasks-api para os testes de contrato e de integracao (SPEC-035, T024).

O banco e o PostgreSQL de `TASKS_TEST_POSTGRES_URL`. A Auth API e as demais dependencias
sao dubles em memoria (`stubs.py`). O access token de teste tem a forma `user-1` ou
`user-1|tasks.tasks.create,tasks.tasks.read`: o usuario e as permissoes que a Auth API
devolveria; `recusado` faz a Auth API recusar o token.

Os dubles de Usuarios, Estrutura e Arquivos ficam prontos aqui e sao ligados as
dependencias do app quando os clientes reais entrarem (Fase 4).
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker
from stubs import FakeJobTitles, FakeManagers, FakePhotoUrls, FakeUsers

from tasks_api.api.dependencies import (
    get_audit_trail,
    get_permission_resolver,
    get_session_factory,
)
from tasks_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from tasks_api.domain.permissions import (
    TASKS_CREATE,
    TASKS_READ,
    GrantedPermission,
    Principal,
)
from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.database import create_session_factory
from tasks_api.main import create_app

ALL_PERMISSIONS = (TASKS_CREATE, TASKS_READ)


def token(user_id: str, *permissions: str) -> dict[str, str]:
    """Cabecalho `Authorization` de teste; sem permissoes, use `token(user, *())`."""

    value = user_id if not permissions else f"{user_id}|{','.join(permissions)}"
    return {"Authorization": f"Bearer {value}"}


def full_token(user_id: str) -> dict[str, str]:
    """Token com as duas permissoes de Tarefas, como todos os perfis (D3)."""

    return token(user_id, *ALL_PERMISSIONS)


class FakePermissionResolver:
    """Auth API em memoria; `down = True` simula a Auth API fora do ar."""

    def __init__(self) -> None:
        self.down = False

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        if self.down:
            raise PermissionResolutionUnavailableError
        if access_token == "recusado":
            raise AccessTokenRejectedError
        user_id, _, raw = access_token.partition("|")
        permissions = tuple(GrantedPermission(code) for code in raw.split(",") if code)
        return Principal(user_id=user_id, permissions=permissions)


@dataclass
class TasksTestApp:
    client: TestClient
    auth: FakePermissionResolver
    users: FakeUsers
    job_titles: FakeJobTitles
    photos: FakePhotoUrls
    managers: FakeManagers
    audit: InMemoryAuditTrail
    session_factory: sessionmaker


def build_tasks_app(engine: Engine) -> TasksTestApp:
    auth = FakePermissionResolver()
    audit = InMemoryAuditTrail()
    session_factory = create_session_factory(engine)
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    app.dependency_overrides[get_permission_resolver] = lambda: auth
    app.dependency_overrides[get_audit_trail] = lambda: audit
    return TasksTestApp(
        client=TestClient(app),
        auth=auth,
        users=FakeUsers(),
        job_titles=FakeJobTitles(),
        photos=FakePhotoUrls(),
        managers=FakeManagers(),
        audit=audit,
        session_factory=session_factory,
    )
