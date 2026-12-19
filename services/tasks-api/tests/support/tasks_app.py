"""App do tasks-api para os testes de contrato e de integracao (SPEC-035, T024).

O banco e o PostgreSQL de `TASKS_TEST_POSTGRES_URL`. A Auth API e as demais dependencias
sao dubles em memoria (`stubs.py`). O access token de teste tem a forma `user-1` ou
`user-1|tasks.tasks.create,tasks.tasks.read`: o usuario e as permissoes que a Auth API
devolveria; `recusado` faz a Auth API recusar o token.

Os dubles de Usuarios, Estrutura e Arquivos substituem os clientes reais (T060). O
Servico de Notificacoes e o `FakeNotificationPublisher`, que guarda os eventos publicados
(SPEC-037); `down = True` simula o servico fora do ar.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker
from stubs import (
    FakeJobTitles,
    FakeManagedUnits,
    FakeManagers,
    FakeNotificationPublisher,
    FakePhotoUrls,
    FakeUsers,
)

from tasks_api.api.dependencies import (
    get_audit_trail,
    get_job_titles,
    get_managed_units,
    get_notification_publisher,
    get_permission_resolver,
    get_photo_urls,
    get_session_factory,
    get_user_directory,
)
from tasks_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from tasks_api.domain.permissions import (
    TASKS_CREATE,
    TASKS_READ,
    TASKS_UPDATE,
    GrantedPermission,
    Principal,
)
from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.database import create_session_factory
from tasks_api.main import create_app

ALL_PERMISSIONS = (TASKS_CREATE, TASKS_READ, TASKS_UPDATE)


def token(user_id: str, *permissions: str) -> dict[str, str]:
    """Cabecalho `Authorization` de teste; sem permissoes, use `token(user, *())`."""

    value = user_id if not permissions else f"{user_id}|{','.join(permissions)}"
    return {"Authorization": f"Bearer {value}"}


def full_token(user_id: str) -> dict[str, str]:
    """Token com as tres permissoes de Tarefas, como todos os perfis (D2 da SPEC-036)."""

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
    managed_units: FakeManagedUnits
    session_factory: sessionmaker
    notifications: FakeNotificationPublisher


def build_tasks_app(engine: Engine) -> TasksTestApp:
    auth = FakePermissionResolver()
    audit = InMemoryAuditTrail()
    session_factory = create_session_factory(engine)
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    app.dependency_overrides[get_permission_resolver] = lambda: auth
    app.dependency_overrides[get_audit_trail] = lambda: audit
    users, job_titles, photos = FakeUsers(), FakeJobTitles(), FakePhotoUrls()
    app.dependency_overrides[get_user_directory] = lambda: users
    app.dependency_overrides[get_job_titles] = lambda: job_titles
    app.dependency_overrides[get_photo_urls] = lambda: photos
    managed_units = FakeManagedUnits()
    app.dependency_overrides[get_managed_units] = lambda: managed_units
    notifications = FakeNotificationPublisher()
    app.dependency_overrides[get_notification_publisher] = lambda: notifications
    return TasksTestApp(
        client=TestClient(app),
        auth=auth,
        users=users,
        job_titles=job_titles,
        photos=photos,
        managers=FakeManagers(),
        audit=audit,
        managed_units=managed_units,
        session_factory=session_factory,
        notifications=notifications,
    )
