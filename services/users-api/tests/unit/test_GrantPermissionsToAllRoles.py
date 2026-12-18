"""Concessao das permissoes de Tarefas a todos os perfis (SPEC-035, T027; SPEC-036, T018).

Casos "Permissoes (D3)" do contracts/README.md da SPEC-035 e "Permissoes (D2)" do da
SPEC-036.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api import grant_permissions_to_all_roles as command
from users_api.application.role_service import RoleService
from users_api.domain.audit import AuditAction
from users_api.grant_permissions_to_all_roles import (
    PERMISSIONS_TO_GRANT,
    CatalogNotRegisteredError,
    Commands,
    grant_to_all_roles,
    main,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.settings import UsersSettings

LOCAL = UsersSettings(sura_env="local")
TASKS = set(PERMISSIONS_TO_GRANT)


@dataclass
class FakeInvalidator:
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def invalidate_all(self, correlation_id: str | None) -> None:
        raise AssertionError("o comando invalida so os usuarios dos perfis alterados")

    def invalidate_users(self, user_ids: Sequence[str], correlation_id: str | None) -> None:
        self.calls.append(tuple(user_ids))


@dataclass
class Harness:
    factory: sessionmaker[Session]
    invalidator: FakeInvalidator
    audit: InMemoryAuditTrail

    @property
    def repository(self) -> PostgresAuthorizationRepository:
        return PostgresAuthorizationRepository(self.factory)

    @property
    def service(self) -> RoleService:
        return RoleService(self.repository, self.invalidator, self.audit)

    def run(self) -> int:
        return main(LOCAL, commands_factory=lambda settings: Commands(self.repository, self.service))

    def grants(self) -> dict[str, set[str]]:
        with self.factory() as session:
            rows = session.execute(
                select(RolePermissionModel.role_code, RolePermissionModel.permission_code)
            ).all()
        result: dict[str, set[str]] = {}
        for role, code in rows:
            result.setdefault(role, set()).add(code)
        return result


class _Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[dict] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(json.loads(record.getMessage()))


@pytest.fixture
def records(monkeypatch: pytest.MonkeyPatch) -> _Records:
    handler = _Records()
    logger = logging.getLogger("tests.users_api.grant_permissions_to_all_roles")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    monkeypatch.setattr(command, "_json_stdout_logger", lambda name: logger)
    return handler


def _permission(code: str, service: str) -> PermissionModel:
    return PermissionModel(
        code=code, service=service, description=code, allowed_scopes=[], discontinued=False
    )


@pytest.fixture
def harness() -> Harness:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="admin", name="Administrador", protected=True),
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="governanca", name="Governança", protected=False),
                _permission("users.users.read", "users"),
                _permission("tasks.tasks.create", "tasks"),
                _permission("tasks.tasks.read", "tasks"),
                _permission("tasks.tasks.update", "tasks"),
                UserModel(id="u-1", email="u-1@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add_all(
            [
                RolePermissionModel(role_code="recepcao", permission_code="users.users.read"),
                RolePermissionModel(role_code="governanca", permission_code="tasks.tasks.read"),
                UserRoleModel(user_id="u-1", role_code="recepcao"),
            ]
        )
    return Harness(factory, FakeInvalidator(), InMemoryAuditTrail())


def test_acrescenta_sem_retirar_nenhuma_permissao(harness: Harness) -> None:
    summary = grant_to_all_roles(harness.repository, harness.service, "corr-1")

    assert set(summary.changed) == {"recepcao", "governanca"}
    assert harness.grants() == {
        "recepcao": {"users.users.read", *TASKS},
        "governanca": TASKS,
    }
    # O `admin` recebe pelo ADR-030; nenhuma linha e gravada para ele.
    assert "admin" not in harness.grants()


def test_um_evento_de_auditoria_por_perfil_alterado(harness: Harness) -> None:
    grant_to_all_roles(harness.repository, harness.service, "corr-1")

    events = harness.audit.events
    assert {event.resource_id for event in events} == {"recepcao", "governanca"}
    assert all(event.action is AuditAction.ROLE_PERMISSIONS_REPLACED for event in events)
    assert all(event.correlation_id == "corr-1" for event in events)
    # O cache de quem tem o perfil alterado e invalidado (ADR-030).
    assert ("u-1",) in harness.invalidator.calls


def test_perfil_que_ja_tem_as_tres_nao_muda(harness: Harness) -> None:
    grant_to_all_roles(harness.repository, harness.service, "corr-1")
    harness.audit.events.clear()
    before = harness.grants()

    summary = grant_to_all_roles(harness.repository, harness.service, "corr-2")

    assert summary.changed == ()
    assert set(summary.unchanged) == {"recepcao", "governanca"}
    assert harness.grants() == before
    assert harness.audit.events == []


def test_perfil_com_as_duas_da_spec_035_recebe_so_a_terceira(harness: Harness) -> None:
    # SPEC-036, D2: ambiente que ja tinha recebido as duas primeiras.
    grant_to_all_roles(
        harness.repository,
        harness.service,
        "corr-1",
        permissions=("tasks.tasks.create", "tasks.tasks.read"),
    )
    harness.audit.events.clear()
    before = harness.grants()

    first = grant_to_all_roles(harness.repository, harness.service, "corr-2")
    events = list(harness.audit.events)
    second = grant_to_all_roles(harness.repository, harness.service, "corr-3")

    assert set(first.changed) == {"recepcao", "governanca"}
    assert harness.grants() == {
        role: codes | {"tasks.tasks.update"} for role, codes in before.items()
    }
    assert sorted(event.resource_id for event in events) == ["governanca", "recepcao"]
    assert second.changed == ()
    assert harness.audit.events == events


def test_catalogo_ausente_falha_sem_mudar_nada(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.query(RolePermissionModel).filter_by(permission_code="tasks.tasks.read").delete()
        session.query(PermissionModel).filter_by(service="tasks").delete()

    with pytest.raises(CatalogNotRegisteredError) as exc_info:
        grant_to_all_roles(harness.repository, harness.service, "corr-1")

    assert set(exc_info.value.missing) == TASKS
    assert harness.audit.events == []


def test_main_termina_com_zero_e_informa_os_perfis(
    harness: Harness, records: _Records
) -> None:
    assert harness.run() == 0

    [record] = records.lines
    assert set(record["changed"]) == {"recepcao", "governanca"}


def test_main_sem_catalogo_termina_com_codigo_um(
    harness: Harness, records: _Records
) -> None:
    with harness.factory.begin() as session:
        session.query(RolePermissionModel).filter_by(permission_code="tasks.tasks.read").delete()
        session.query(PermissionModel).filter_by(service="tasks").delete()

    assert harness.run() == 1
    [record] = records.lines
    assert record["reason"] == "catalog_not_registered"
