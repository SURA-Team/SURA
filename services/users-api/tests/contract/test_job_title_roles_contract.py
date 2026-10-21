"""`getJobTitleRoles` e `replaceJobTitleRoles` do contrato de Usuarios (TASK-USER-010)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_job_title_directory,
    get_job_title_roles_repository,
    get_permission_resolver,
)
from users_api.application.ports.job_title_roles import (
    JobTitleDirectoryUnavailableError,
    JobTitleReadDeniedError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.permissions import (
    JOB_TITLE_ROLES_UPDATE,
    ROLES_READ,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    RoleModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_job_title_roles_repository import (
    PostgresJobTitleRolesRepository,
)
from users_api.main import app

PATH = "/api/v1/job-title-roles/job-title-receptionist"
PERMISSIONS = {
    "pode-tudo": (GrantedPermission(ROLES_READ), GrantedPermission(JOB_TITLE_ROLES_UPDATE)),
    "so-le": (GrantedPermission(ROLES_READ),),
}


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        return Principal(permissions=PERMISSIONS.get(access_token, ()), user_id="user-admin")


@dataclass
class FakeDirectory:
    """Estrutura Organizacional: situacao por cargo; ausente e inexistente."""

    statuses: dict[str, str] = field(
        default_factory=lambda: {"job-title-receptionist": "active", "job-title-old": "inactive"}
    )
    available: bool = True
    denied: bool = False
    calls: list[tuple[str, str, str | None]] = field(default_factory=list)

    def get_status(self, job_title_id: str, access_token: str, correlation_id: str | None) -> str | None:
        self.calls.append((job_title_id, access_token, correlation_id))
        if self.denied:
            raise JobTitleReadDeniedError
        if not self.available:
            raise JobTitleDirectoryUnavailableError
        return self.statuses.get(job_title_id)


@dataclass
class SpyInvalidator:
    """`invalidate_all` e a unica operacao da porta de invalidacao do cache."""

    calls: list[str | None] = field(default_factory=list)

    def invalidate_all(self, correlation_id: str | None) -> None:
        self.calls.append(correlation_id)


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    directory: FakeDirectory
    audit: InMemoryAuditTrail
    invalidator: SpyInvalidator

    def get(self, path: str = PATH, token: str = "pode-tudo"):
        return self.client.get(path, headers={"Authorization": f"Bearer {token}"})

    def put(self, roles, path: str = PATH, token: str = "pode-tudo"):
        return self.client.put(
            path,
            json={"roles": roles},
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def stored(self, job_title_id: str = "job-title-receptionist") -> list[str]:
        with self.factory() as session:
            return sorted(
                session.scalars(
                    select(JobTitleRoleModel.role_code).where(
                        JobTitleRoleModel.job_title_id == job_title_id
                    )
                )
            )


@pytest.fixture
def api() -> Iterator[Api]:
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
                RoleModel(code="caixa", name="Caixa", protected=False),
                RoleModel(code="auditoria", name="Auditoria", protected=True),
                UserModel(id="user-1", email="user-1@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add(JobTitleRoleModel(job_title_id="job-title-receptionist", role_code="recepcao"))
        session.add(UserRoleModel(user_id="user-1", role_code="recepcao"))

    directory = FakeDirectory()
    audit = InMemoryAuditTrail()
    invalidator = SpyInvalidator()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_job_title_roles_repository] = (
        lambda: PostgresJobTitleRolesRepository(factory)
    )
    app.dependency_overrides[get_job_title_directory] = lambda: directory
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_authorization_cache_invalidator] = lambda: invalidator

    try:
        yield Api(TestClient(app), factory, directory, audit, invalidator)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


def test_consulta_devolve_os_perfis_do_cargo(api: Api) -> None:
    response = api.get()

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "jobTitleId": "job-title-receptionist",
            "roles": [{"code": "recepcao", "name": "Recepção"}],
        },
    }


def test_cargo_sem_perfil_ou_desconhecido_devolve_lista_vazia(api: Api) -> None:
    response = api.get("/api/v1/job-title-roles/job-title-desconhecido")

    assert response.status_code == 200
    assert response.json()["data"] == {"jobTitleId": "job-title-desconhecido", "roles": []}
    # A consulta nao depende de Estrutura Organizacional.
    assert api.directory.calls == []


def test_substituicao_troca_a_lista_inteira(api: Api) -> None:
    response = api.put(["caixa"])

    assert response.status_code == 200
    assert response.json()["data"]["roles"] == [{"code": "caixa", "name": "Caixa"}]
    assert api.get().json()["data"]["roles"] == [{"code": "caixa", "name": "Caixa"}]
    assert api.directory.calls == [("job-title-receptionist", "pode-tudo", "corr-1")]


@pytest.mark.parametrize(
    "roles",
    [[], ["recepcao", "recepcao"], ["nao-existe"], ["Maiusculo"], ["admin", "nao-existe"]],
    ids=["vazia", "repetido", "inexistente", "fora-do-padrao", "admin-com-inexistente"],
)
def test_lista_invalida_retorna_400_em_roles_e_nada_muda(api: Api, roles: list[str]) -> None:
    response = api.put(roles)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": "roles"}
    assert api.stored() == ["recepcao"]
    # O corpo invalido e recusado antes de consultar Estrutura Organizacional.
    assert api.directory.calls == []


@pytest.mark.parametrize("protegido", ["admin", "auditoria"])
def test_perfil_protegido_retorna_409_role_is_protected(api: Api, protegido: str) -> None:
    response = api.put([protegido, "caixa"])

    assert response.status_code == 409
    assert _error(response)["code"] == "ROLE_IS_PROTECTED"
    assert api.stored() == ["recepcao"]
    assert api.directory.calls == []


def test_estrutura_recusa_quem_chama_retorna_403_e_nada_muda(api: Api) -> None:
    api.directory.denied = True

    response = api.put(["caixa"])

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert _error(response)["details"] == {"requiredPermission": "structures.jobTitles.read"}
    assert api.stored() == ["recepcao"]


@pytest.mark.parametrize("job_title_id", ["job-title-old", "job-title-nao-existe"])
def test_cargo_inativo_ou_inexistente_retorna_400_em_job_title_id(
    api: Api, job_title_id: str
) -> None:
    response = api.put(["caixa"], path=f"/api/v1/job-title-roles/{job_title_id}")

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "jobTitleId"}
    assert api.stored(job_title_id) == []


def test_estrutura_indisponivel_retorna_503_e_nada_muda(api: Api) -> None:
    api.directory.available = False

    response = api.put(["caixa"])

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.stored() == ["recepcao"]


def test_substituicao_nao_altera_quem_ja_ocupa_o_cargo(api: Api) -> None:
    api.put(["caixa"])

    with api.factory() as session:
        roles = list(session.scalars(select(UserRoleModel.role_code)))

    assert roles == ["recepcao"]


def test_substituicao_nao_invalida_o_cache_de_ninguem(api: Api) -> None:
    response = api.put(["caixa"])

    assert response.status_code == 200
    assert api.invalidator.calls == []


def test_sem_permissao_retorna_403_nas_duas_operacoes(api: Api) -> None:
    read = api.get(token="sem-nada")
    write = api.put(["caixa"], token="so-le")

    assert (read.status_code, write.status_code) == (403, 403)
    assert _error(read)["details"] == {"requiredPermission": "users.roles.read"}
    assert _error(write)["details"] == {"requiredPermission": "users.jobTitleRoles.update"}
    assert api.stored() == ["recepcao"]


def test_substituicao_gera_auditoria_com_os_campos_do_adr_008(api: Api) -> None:
    api.put(["caixa", "recepcao"])

    [event] = api.audit.events
    # Quem, acao, recurso, resultado, data e hora e correlacao (ADR-008).
    assert event.user_id == "user-admin"
    assert event.action is AuditAction.JOB_TITLE_ROLES_REPLACED
    assert (event.resource_type, event.resource_id) == ("jobTitleRoles", "job-title-receptionist")
    assert event.success is True
    assert event.created_at is not None
    assert event.correlation_id == "corr-1"
    assert event.metadata == {"roles": ["caixa", "recepcao"]}


def test_campo_desconhecido_no_corpo_retorna_400(api: Api) -> None:
    response = api.client.put(
        PATH,
        json={"roles": ["caixa"], "extra": 1},
        headers={"Authorization": "Bearer pode-tudo"},
    )

    assert response.status_code == 400
    assert api.stored() == ["recepcao"]
