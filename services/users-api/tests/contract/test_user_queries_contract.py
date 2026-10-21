"""`getUser` e `listUsers` do contrato de Usuarios (TASK-USER-006).

Estrutura Organizacional entra por um fake do `StructureDirectory` (ADR-021), como na
TASK-USER-005. O criterio 4 (escopo do ADR-007) fica PENDENTE: so a permissao sem escopo
consulta.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_permission_resolver,
    get_structure_directory,
    get_user_directory,
)
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames, NamedRef
from users_api.domain.permissions import USERS_READ, GrantedPermission, Principal
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.main import app

PATH = "/api/v1/users"
FUTURE = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)
PAST = datetime(2020, 1, 1, 12, 0, tzinfo=UTC)

PROPERTY_NAMES = {"property-1": "Sede Curitiba", "property-2": "Hotel Litoral"}
SECTOR_NAMES = {"sector-reception": "Recepção", "sector-kitchen": "Cozinha"}
JOB_TITLE_NAMES = {"jt-recep": "Recepcionista", "jt-cook": "Cozinheiro"}
# So a property-1 tem responsavel.
MANAGERS = {"property-1": NamedRef("user-gestor", "Gil Souza")}


class Resolver:
    """Por token: `pode-ler`, `com-escopo` (so condicional) e qualquer outro sem nada."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        if access_token == "pode-ler":
            return Principal((GrantedPermission(USERS_READ),), user_id="user-ana")
        if access_token == "com-escopo":
            return Principal((GrantedPermission(USERS_READ, "property"),), user_id="user-ana")
        return Principal(())


@dataclass
class Structure:
    """`names` de Estrutura, com o responsavel de cada propriedade."""

    error: Exception | None = None
    calls: list[tuple] = field(default_factory=list)

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        ids = (sorted(set(property_ids)), sorted(set(sector_ids)), sorted(set(job_title_ids)))
        self.calls.append((*ids, access_token, correlation_id))
        if self.error is not None:
            raise self.error
        return LinkNames(
            {item: PROPERTY_NAMES[item] for item in ids[0]},
            {item: SECTOR_NAMES[item] for item in ids[1]},
            {item: JOB_TITLE_NAMES[item] for item in ids[2]},
            {item: MANAGERS[item] for item in ids[0] if item in MANAGERS},
        )


def _user(
    user_id: str,
    status: str = "active",
    *,
    name: tuple[str, str] | None = None,
    created: datetime = datetime(2026, 10, 1, 10, 0, tzinfo=UTC),
    link: tuple[str, str, str] | None = ("property-1", "sector-reception", "jt-recep"),
    roles: tuple[str, ...] = (),
    **columns,
) -> list:
    """Usuario com vinculo e perfis opcionais."""

    first_name, last_name = name or (None, None)
    rows: list = [
        UserModel(
            id=user_id,
            email=f"{user_id}@exemplo.com",
            status=status,
            first_name=first_name,
            last_name=last_name,
            created_at=created,
            **columns,
        )
    ]
    if link is not None:
        property_id, sector_id, job_title_id = link
        rows.append(
            UserOfficialLinkModel(
                user_id=user_id, property_id=property_id, sector_id=sector_id, job_title_id=job_title_id
            )
        )
    rows += [UserRoleModel(user_id=user_id, role_code=role) for role in roles]
    return rows


def _invited(user_id: str, **columns) -> list:
    """Convidado pela Ana, sem nome, com o envio concluido."""

    values = {
        "invited_by": "user-ana",
        "invitation_sent_at": datetime(2026, 10, 20, 10, 0, tzinfo=UTC),
        "invitation_expires_at": FUTURE,
        "admission_date": date(2026, 10, 5),
    } | columns
    return _user(
        user_id,
        "invited",
        created=datetime(2026, 10, 20, 9, 0, tzinfo=UTC),
        link=("property-2", "sector-kitchen", "jt-cook"),
        roles=("cozinha",),
        **values,
    )


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: Structure
    audit: InMemoryAuditTrail

    def get(self, path: str = PATH, token: str = "pode-ler", **params):
        headers = {"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"}
        return self.client.get(path, headers=headers, params=params)

    def status(self, user_id: str) -> str:
        with self.factory() as session:
            return session.get(UserModel, user_id).status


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
                RoleModel(code="cozinha", name="Cozinha", protected=False),
            ]
        )
        session.flush()
        session.add_all(
            _user("user-ana", name=("Ana", "Prado"), roles=("admin",), admission_date=date(2026, 9, 1))
            + _user(
                "user-bruno",
                name=("Bruno", "Carvalho"),
                created=datetime(2026, 10, 5, 12, 0, tzinfo=UTC),
                link=("property-2", "sector-kitchen", "jt-cook"),
                roles=("cozinha",),
            )
            + _user(
                "user-carla",
                "inactive",
                name=("Carla", "Dias"),
                created=datetime(2026, 10, 3, 8, 0, tzinfo=UTC),
                roles=("recepcao",),
            )
            + _user("user-pend", "registration_pending", created=datetime(2026, 10, 10, 9, 0, tzinfo=UTC))
            + _user(
                "admin-inicial",
                name=("Zeca", "Admin"),
                created=datetime(2026, 9, 30, 23, 59, tzinfo=UTC),
                link=None,
                roles=("admin",),
            )
            + _invited("conv-1")
            + _invited("conv-pendente", invitation_sent_at=None, invitation_expires_at=None)
            + _invited(
                "conv-vencido",
                invitation_sent_at=datetime(2019, 12, 31, 12, 0, tzinfo=UTC),
                invitation_expires_at=PAST,
            )
        )

    structure, audit = Structure(), InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: Resolver()
    app.dependency_overrides[get_user_directory] = lambda: PostgresUserDirectory(factory)
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(factory)
    app.dependency_overrides[get_structure_directory] = lambda: structure
    app.dependency_overrides[get_audit_trail] = lambda: audit

    try:
        yield Api(TestClient(app), factory, structure, audit)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


# Criterio 5 --------------------------------------------------------------------------


def test_detalhe_devolve_dados_cadastrais_situacao_vinculo_gestor_e_documentos(api: Api) -> None:
    response = api.get(f"{PATH}/user-ana")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "id": "user-ana",
            "name": "Ana Prado",
            "firstName": "Ana",
            "lastName": "Prado",
            "email": "user-ana@exemplo.com",
            "status": "active",
            "officialLink": {
                "property": {"id": "property-1", "name": "Sede Curitiba"},
                "sector": {"id": "sector-reception", "name": "Recepção"},
                "jobTitle": {"id": "jt-recep", "name": "Recepcionista"},
            },
            "admissionDate": "2026-09-01",
            "manager": {"id": "user-gestor", "name": "Gil Souza"},
            "documentFileIds": [],
            "createdAt": "2026-10-01T10:00:00Z",
        },
    }
    assert api.structure.calls == [
        (["property-1"], ["sector-reception"], ["jt-recep"], "pode-ler", "corr-1")
    ]


def test_gestor_e_omitido_quando_a_propriedade_nao_tem_responsavel(api: Api) -> None:
    data = api.get(f"{PATH}/user-bruno").json()["data"]

    assert data["officialLink"]["property"] == {"id": "property-2", "name": "Hotel Litoral"}
    assert "manager" not in data


def test_detalhe_mostra_o_inativo_sem_vinculo_e_sem_gestor_sem_consultar_estrutura(api: Api) -> None:
    response = api.get(f"{PATH}/user-carla")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "inactive"
    assert "officialLink" not in data
    assert "manager" not in data
    assert api.structure.calls == []


def test_usuario_sem_vinculo_sai_sem_vinculo_e_sem_gestor(api: Api) -> None:
    data = api.get(f"{PATH}/admin-inicial").json()["data"]

    assert "officialLink" not in data
    assert "manager" not in data


def test_detalhe_do_convidado_traz_o_convite_e_omite_o_nome(api: Api) -> None:
    data = api.get(f"{PATH}/conv-1").json()["data"]

    assert "name" not in data
    assert data["status"] == "invited"
    assert data["invitation"] == {
        "invitedBy": {"id": "user-ana", "name": "Ana Prado"},
        "sentAt": "2026-10-20T10:00:00Z",
        "expiresAt": "2030-01-01T12:00:00Z",
    }


def test_usuario_que_nao_esta_em_convite_nao_traz_invitation(api: Api) -> None:
    with api.factory.begin() as session:
        user = session.get(UserModel, "user-bruno")
        user.invited_by = "user-ana"
        user.invitation_sent_at = user.invitation_expires_at = PAST

    assert "invitation" not in api.get(f"{PATH}/user-bruno").json()["data"]


def test_detalhe_expira_antes_o_convite_vencido(api: Api) -> None:
    data = api.get(f"{PATH}/conv-vencido").json()["data"]

    assert data["status"] == "invitation_expired"
    assert api.status("conv-vencido") == "invitation_expired"
    assert [event.resource_id for event in api.audit.events if event.action is AuditAction.INVITATION_EXPIRED] == [
        "conv-vencido"
    ]


# Erros -------------------------------------------------------------------------------


@pytest.mark.parametrize("user_id", ["user-nao-existe", "conv-pendente"], ids=["inexistente", "envio-pendente"])
def test_usuario_inexistente_ou_ainda_nao_apresentado_retorna_404(api: Api, user_id: str) -> None:
    response = api.get(f"{PATH}/{user_id}")

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


def test_estrutura_indisponivel_no_detalhe_retorna_503(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.get(f"{PATH}/user-ana")

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


def test_estrutura_recusa_quem_consulta_retorna_403(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("structures.properties.read")

    response = api.get(f"{PATH}/user-ana")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "structures.properties.read"}


# O escopo do ADR-007 (criterio 4) esta PENDENTE: a permissao condicional nao autoriza.
@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_detalhe_sem_permissao_irrestrita_retorna_403(api: Api, token: str) -> None:
    response = api.get(f"{PATH}/user-ana", token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": USERS_READ}
    assert api.structure.calls == []


def test_detalhe_recusa_parametro_de_consulta(api: Api) -> None:
    response = api.get(f"{PATH}/user-ana", extra="1")

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"


def test_detalhe_sem_token_retorna_401(api: Api) -> None:
    response = api.client.get(f"{PATH}/user-ana")

    assert response.status_code == 401
