"""`transferUser` do contrato de Usuarios (TASK-USER-017, FEAT-USER-005, ADR-016, ADR-030).

Banco SQLite em memoria com o repositorio real; Estrutura Organizacional, a arvore de
cargos, a Auth API e a auditoria sao dubles. Os responsaveis de propriedade (SPEC-013,
ADR-040) passam pelo cliente real, com o org-api substituido por um duble
(`org_api_property_managers_double`).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from openapi_support import assert_matches
from org_api_property_managers_double import (
    OrgApiDouble,
    invalid_primary_managers,
    last_manager,
    primary_manager,
    result,
    unavailable,
)
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_chat_member_sync,
    get_official_link_repository,
    get_permission_resolver,
    get_property_managers,
    get_structure_directory,
    get_structure_names,
    get_user_directory,
    get_user_link_repository,
    get_user_repository,
)
from users_api.api.transfer import get_job_title_hierarchy, get_transfer_repository
from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidFieldError,
)
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.domain.permissions import (
    LINKS_READ,
    PERSONAL_DATA_READ,
    USERS_TRANSFER,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserModel,
    UserOfficialLinkHistoryModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.main import app

# Arvore de cargos: cargo -> superior imediato.
PARENTS = {
    "jt-recep": "jt-gerente-recep",
    "jt-gerente-recep": "jt-gerente-hotel",
    "jt-cozinheiro": "jt-gerente-hotel",
    "jt-aux-recep": "jt-recep",
}
NAMES = {
    "property-1": "Sede Curitiba",
    "property-2": "Hotel Rede Andrade Centro",
    "sector-reception": "Recepção",
    "sector-kitchen": "Cozinha",
    "jt-recep": "Recepcionista",
    "jt-aux-recep": "Auxiliar de recepção",
    "jt-gerente-recep": "Gerente de recepção",
    "jt-cozinheiro": "Cozinheiro",
}
MANAGER = NamedRef("user-20", "Bruno Costa")

# (id, situacao, perfis, vinculo)
USERS = [
    ("admin-1", "active", ("admin",), None),
    ("admin-2", "active", ("admin",), None),
    ("gerente", "active", ("gerencia",), ("property-1", "sector-reception", "jt-gerente-recep")),
    ("recep", "active", ("recepcao",), ("property-1", "sector-reception", "jt-recep")),
    ("cozinheiro", "active", ("cozinha",), ("property-1", "sector-kitchen", "jt-cozinheiro")),
    ("pendente", "registration_pending", ("recepcao",), ("property-1", "sector-reception", "jt-recep")),
    ("bloqueado", "blocked", ("recepcao",), ("property-1", "sector-reception", "jt-recep")),
    ("inativo", "inactive", ("recepcao",), None),
    ("convidado", "invited", ("recepcao",), ("property-1", "sector-reception", "jt-recep")),
    ("admin-colab", "active", ("admin", "recepcao"), ("property-1", "sector-reception", "jt-recep")),
    ("sem-vinculo", "active", ("recepcao",), None),
    ("recep-p2", "active", ("recepcao",), ("property-2", "sector-reception", "jt-recep")),
]

SAME_JOB = {"propertyId": "property-2", "sectorId": "sector-reception", "jobTitleId": "jt-recep"}
NEW_JOB = {"propertyId": "property-1", "sectorId": "sector-kitchen", "jobTitleId": "jt-cozinheiro"}


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        grants = {
            "admin": ((GrantedPermission(USERS_TRANSFER), GrantedPermission(LINKS_READ)), "admin-1"),
            "com-dados": (
                (GrantedPermission(USERS_TRANSFER), GrantedPermission(PERSONAL_DATA_READ)),
                "admin-1",
            ),
            "sem-escopo": ((GrantedPermission(USERS_TRANSFER),), "gerente"),
            "escopo-property": ((GrantedPermission(USERS_TRANSFER, "property"),), "gerente"),
            "escopo-sector": ((GrantedPermission(USERS_TRANSFER, "sector"),), "gerente"),
            "escopo-team": ((GrantedPermission(USERS_TRANSFER, "team"),), "gerente"),
            "escopo-sem-vinculo": ((GrantedPermission(USERS_TRANSFER, "property"),), "sem-vinculo"),
        }
        permissions, user_id = grants.get(access_token, ((), "recep"))
        return Principal(permissions, user_id=user_id)


@dataclass
class FakeStructure:
    error: Exception | None = None
    calls: list[str] = field(default_factory=list)

    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        self.calls.append(f"resolve:{access_token}:{correlation_id}")
        if self.error is not None:
            raise self.error
        if sector_id == "sector-inativo":
            raise InvalidFieldError("sectorId")
        if job_title_id == "jt-outro-setor":
            raise InvalidFieldError("jobTitleId")
        return OfficialLinkNames(
            NamedRef(property_id, NAMES[property_id]),
            NamedRef(sector_id, NAMES[sector_id]),
            NamedRef(job_title_id, NAMES[job_title_id]),
        )

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        self.calls.append("names")
        if self.error is not None:
            raise self.error
        props = list(property_ids)
        return LinkNames(
            properties={p: NAMES[p] for p in props},
            sectors={s: NAMES[s] for s in sector_ids},
            job_titles={j: NAMES[j] for j in job_title_ids},
            managers={p: MANAGER for p in props if p == "property-2"},
        )


@dataclass
class FakeHierarchy:
    error: Exception | None = None
    calls: list[str] = field(default_factory=list)

    def ancestors(self, job_title_id, access_token, correlation_id):
        self.calls.append(job_title_id)
        if self.error is not None:
            raise self.error
        chain = []
        current = PARENTS.get(job_title_id)
        while current is not None:
            chain.append(current)
            current = PARENTS.get(current)
        return tuple(chain)


@dataclass
class FakeInvalidator:
    failing: bool = False
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def invalidate_all(self, correlation_id):  # pragma: no cover - nao usado aqui
        raise AssertionError("A transferencia invalida so o usuario")

    def invalidate_users(self, user_ids, correlation_id):
        self.calls.append(tuple(user_ids))
        if self.failing:
            raise AuthorizationCacheUnavailableError


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: FakeStructure
    hierarchy: FakeHierarchy
    invalidator: FakeInvalidator
    audit: InMemoryAuditTrail
    org: OrgApiDouble

    def transfer(self, user_id: str, body: dict, token: str = "admin", query: str = ""):
        return self.client.post(
            f"/api/v1/users/{user_id}/transfer{query}",
            json=body,
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def link(self, user_id: str) -> tuple[str, str, str] | None:
        with self.factory() as session:
            link = session.get(UserOfficialLinkModel, user_id)
            return (link.property_id, link.sector_id, link.job_title_id) if link else None

    def links(self, user_id: str) -> int:
        with self.factory() as session:
            return len(
                list(
                    session.scalars(
                        select(UserOfficialLinkModel).where(UserOfficialLinkModel.user_id == user_id)
                    )
                )
            )

    def history(self, user_id: str) -> list[UserOfficialLinkHistoryModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(UserOfficialLinkHistoryModel).where(
                        UserOfficialLinkHistoryModel.user_id == user_id
                    )
                )
            )

    def roles(self, user_id: str) -> set[str]:
        with self.factory() as session:
            return set(
                session.scalars(select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id))
            )

    def events(self) -> list:
        return [e for e in self.audit.events if e.action == AuditAction.USER_TRANSFERRED]


class FakeChatMembers:
    """Chat de mentira: guarda o estado avisado por `syncChatMember` (SPEC-022)."""

    def __init__(self) -> None:
        self.states: list = []

    def sync(self, state, correlation_id: str | None) -> None:
        self.states.append(state)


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
        for code in ("admin", "gerencia", "recepcao", "cozinha"):
            session.add(RoleModel(code=code, name=code.title(), protected=code == "admin"))
        for user_id, status, _, _ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name="Nome",
                    last_name=user_id,
                )
            )
        session.flush()
        for user_id, _, roles, link in USERS:
            session.add_all(UserRoleModel(user_id=user_id, role_code=role) for role in roles)
            if link is not None:
                session.add(UserOfficialLinkModel(user_id=user_id, property_id=link[0], sector_id=link[1], job_title_id=link[2]))

    structure, hierarchy = FakeStructure(), FakeHierarchy()
    invalidator, audit = FakeInvalidator(), InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_transfer_repository] = lambda: PostgresTransferRepository(factory)
    app.dependency_overrides[get_user_directory] = lambda: PostgresUserDirectory(factory)
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_user_link_repository] = lambda: PostgresUserLinkRepository(factory)
    app.dependency_overrides[get_structure_directory] = lambda: structure
    app.dependency_overrides[get_job_title_hierarchy] = lambda: hierarchy
    app.dependency_overrides[get_authorization_cache_invalidator] = lambda: invalidator
    app.dependency_overrides[get_audit_trail] = lambda: audit
    org = OrgApiDouble()
    app.dependency_overrides[get_property_managers] = org.client
    app.dependency_overrides[get_structure_names] = org.structure_names
    app.dependency_overrides[get_user_repository] = lambda: PostgresUserRepository(factory)
    app.dependency_overrides[get_chat_member_sync] = FakeChatMembers

    try:
        yield Api(TestClient(app), factory, structure, hierarchy, invalidator, audit, org)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


# Criterio 1 e 2: transferencia valida, vinculo unico e historico ---------------------


def test_transferencia_valida_devolve_200_com_o_novo_vinculo(api: Api) -> None:
    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["id"] == "recep"
    assert data["status"] == "active"
    assert data["officialLink"] == {
        "property": {"id": "property-2", "name": "Hotel Rede Andrade Centro"},
        "sector": {"id": "sector-reception", "name": "Recepção"},
        "jobTitle": {"id": "jt-recep", "name": "Recepcionista"},
    }
    # Gestor derivado do responsavel da propriedade de destino (RN-ORG-118).
    assert data["manager"] == {"id": "user-20", "name": "Bruno Costa"}
    assert api.link("recep") == ("property-2", "sector-reception", "jt-recep")
    assert api.links("recep") == 1


def _with_personal_data(api: Api) -> None:
    with api.factory.begin() as session:
        user = session.get(UserModel, "recep")
        user.cpf, user.phone = "52998224725", "41999998888"
        user.address_postal_code = "80010000"


def test_transferencia_sem_personal_data_read_devolve_os_dados_mascarados(api: Api) -> None:
    # A resposta segue a regra de `getUser` (ADR-055, item 1; SPEC-018, D3).
    _with_personal_data(api)

    response = api.transfer("recep", SAME_JOB)

    body = response.json()
    assert_matches(body, "TransferEnvelope")
    assert body["data"]["maskedEmail"] == "r***@exemplo.com"
    assert body["data"]["maskedCpf"] == "***.982.247-**"
    assert body["data"]["maskedPhone"] == "(41) *****-8888"
    assert not {"email", "cpf", "phone", "address"} & set(body["data"])
    for full in ("recep@exemplo.com", "52998224725", "41999998888"):
        assert full not in response.text


def test_transferencia_com_personal_data_read_devolve_os_dados_completos(api: Api) -> None:
    _with_personal_data(api)

    body = api.transfer("recep", SAME_JOB, token="com-dados").json()

    assert_matches(body, "TransferEnvelope")
    assert body["data"]["email"] == "recep@exemplo.com"
    assert body["data"]["cpf"] == "52998224725"
    assert body["data"]["phone"] == "41999998888"
    assert not {"maskedCpf", "maskedEmail", "maskedPhone", "address"} & set(body["data"])


def test_vinculo_anterior_fica_no_historico_com_data_e_autor(api: Api) -> None:
    api.transfer("recep", SAME_JOB)

    [previous] = api.history("recep")
    assert (previous.property_id, previous.sector_id, previous.job_title_id) == (
        "property-1",
        "sector-reception",
        "jt-recep",
    )
    assert previous.ended_by == "admin-1"
    assert previous.ended_at is not None


def test_duas_transferencias_guardam_os_dois_vinculos_anteriores(api: Api) -> None:
    api.transfer("recep", SAME_JOB)
    api.transfer("recep", {**SAME_JOB, "propertyId": "property-1"})

    assert len(api.history("recep")) == 2
    assert api.links("recep") == 1
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")


def test_usuario_sem_vinculo_recebe_o_primeiro_vinculo_sem_historico(api: Api) -> None:
    response = api.transfer("sem-vinculo", {**SAME_JOB, "roles": ["recepcao"]})

    assert response.status_code == 200
    assert api.link("sem-vinculo") == ("property-2", "sector-reception", "jt-recep")
    assert api.history("sem-vinculo") == []


@pytest.mark.parametrize("user_id", ["pendente", "bloqueado"])
def test_colaborador_pendente_ou_bloqueado_tambem_e_transferido(api: Api, user_id: str) -> None:
    assert api.transfer(user_id, SAME_JOB).status_code == 200


# Criterio 3: destino invalido -------------------------------------------------------


@pytest.mark.parametrize(
    ("override", "field_name"),
    [({"sectorId": "sector-inativo"}, "sectorId"), ({"jobTitleId": "jt-outro-setor"}, "jobTitleId")],
)
def test_destino_incompativel_retorna_400_sem_alterar(api: Api, override: dict, field_name: str) -> None:
    body = {**SAME_JOB, **override}
    if "jobTitleId" in override:
        body["roles"] = ["recepcao"]
    response = api.transfer("recep", body)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field_name}
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")
    assert api.history("recep") == []


@pytest.mark.parametrize("missing", ["propertyId", "sectorId", "jobTitleId"])
def test_destino_incompleto_retorna_400_sem_chamar_estrutura(api: Api, missing: str) -> None:
    body = {k: v for k, v in SAME_JOB.items() if k != missing}
    response = api.transfer("recep", body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": missing}
    assert api.structure.calls == []


@pytest.mark.parametrize(
    "body",
    [
        {**SAME_JOB, "managerId": "user-20"},
        {**SAME_JOB, "propertyId": ""},
        {**NEW_JOB, "roles": None},
        {**NEW_JOB, "roles": ["recepcao", "recepcao"]},
        {**NEW_JOB, "roles": ["Recepcao"]},
    ],
)
def test_corpo_invalido_retorna_400_sem_chamar_estrutura(api: Api, body: dict) -> None:
    response = api.transfer("recep", body)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert api.structure.calls == []


def test_parametro_de_consulta_desconhecido_retorna_400(api: Api) -> None:
    assert api.transfer("recep", SAME_JOB, query="?x=1").status_code == 400


# Criterio 4 e 5: perfis --------------------------------------------------------------


def test_troca_de_cargo_com_roles_substitui_os_perfis_e_invalida_o_cache(api: Api) -> None:
    response = api.transfer("recep", {**NEW_JOB, "roles": ["cozinha"]})

    assert response.status_code == 200
    assert api.roles("recep") == {"cozinha"}
    assert api.invalidator.calls == [("recep",), ("recep",)]


def test_admin_do_usuario_e_mantido_na_troca_de_cargo(api: Api) -> None:
    response = api.transfer("admin-colab", {**NEW_JOB, "roles": ["cozinha"]})

    assert response.status_code == 200
    assert api.roles("admin-colab") == {"admin", "cozinha"}


def test_sem_troca_de_cargo_os_perfis_nao_mudam_e_o_cache_e_invalidado(api: Api) -> None:
    # Toda transferencia invalida o cache do usuario (ADR-030, decisao de 2026-10-23).
    api.transfer("recep", SAME_JOB)

    assert api.roles("recep") == {"recepcao"}
    assert api.invalidator.calls == [("recep",), ("recep",)]


def test_troca_de_cargo_com_os_mesmos_perfis_tambem_invalida_o_cache(api: Api) -> None:
    response = api.transfer("recep", {**NEW_JOB, "roles": ["recepcao"]})

    assert response.status_code == 200
    assert api.invalidator.calls == [("recep",), ("recep",)]


def test_roles_vazio_de_quem_tem_admin_mantem_so_o_admin(api: Api) -> None:
    response = api.transfer("admin-colab", {**NEW_JOB, "roles": []})

    assert response.status_code == 200
    assert api.roles("admin-colab") == {"admin"}


def test_destino_igual_ao_vinculo_atual_retorna_409_sem_historico(api: Api) -> None:
    current = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-recep"}
    response = api.transfer("recep", current)

    assert response.status_code == 409
    assert _error(response)["code"] == "TRANSFER_SAME_DESTINATION"
    assert api.history("recep") == []
    assert api.structure.calls == []
    assert api.invalidator.calls == []


@pytest.mark.parametrize(
    "body",
    [
        NEW_JOB,  # troca de cargo sem roles
        {**SAME_JOB, "roles": ["recepcao"]},  # roles sem troca de cargo
        {**NEW_JOB, "roles": ["admin"]},
        {**NEW_JOB, "roles": ["cozinha", "admin"]},
        {**NEW_JOB, "roles": ["inexistente"]},
    ],
)
def test_roles_recusado_retorna_400_com_o_campo(api: Api, body: dict) -> None:
    response = api.transfer("recep", body)

    assert response.status_code == 400
    assert _error(response) == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "roles"},
    }
    assert api.structure.calls == []
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")


def test_roles_vazio_na_troca_de_cargo_retorna_409_user_without_roles(api: Api) -> None:
    response = api.transfer("recep", {**NEW_JOB, "roles": []})

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_WITHOUT_ROLES"
    assert api.roles("recep") == {"recepcao"}


def test_usuario_inativo_retorna_409_user_already_inactive(api: Api) -> None:
    response = api.transfer("inativo", {**SAME_JOB, "roles": ["recepcao"]})

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_ALREADY_INACTIVE"


def test_convite_pendente_retorna_409_user_invalid_state(api: Api) -> None:
    response = api.transfer("convidado", SAME_JOB)

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"


def test_usuario_inexistente_retorna_404(api: Api) -> None:
    response = api.transfer("ninguem", SAME_JOB)

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


# Criterio 6: permissao, alcance e travas ---------------------------------------------


@pytest.mark.parametrize("token", ["sem-permissao", "escopo-team"])
def test_sem_a_permissao_retorna_403(api: Api, token: str) -> None:
    response = api.transfer("recep", SAME_JOB, token=token)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para realizar esta ação.",
        "details": {"requiredPermission": USERS_TRANSFER},
    }
    assert api.structure.calls == []


def test_sem_escopo_e_sem_admin_transfere_quem_esta_abaixo(api: Api) -> None:
    response = api.transfer("recep", SAME_JOB, token="sem-escopo")

    assert response.status_code == 200
    assert "jt-recep" in api.hierarchy.calls


def test_trava_do_cargo_inferior_retorna_403(api: Api) -> None:
    # O cozinheiro nao esta abaixo do gerente de recepcao na arvore.
    response = api.transfer("cozinheiro", SAME_JOB | {"roles": ["recepcao"]}, token="sem-escopo")

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert api.link("cozinheiro") == ("property-1", "sector-kitchen", "jt-cozinheiro")


def test_trava_do_cargo_inferior_recusa_usuario_sem_vinculo(api: Api) -> None:
    response = api.transfer("sem-vinculo", {**SAME_JOB, "roles": ["recepcao"]}, token="sem-escopo")

    assert response.status_code == 403


def test_trava_do_admin_retorna_403_sem_consultar_estrutura(api: Api) -> None:
    response = api.transfer("admin-colab", SAME_JOB, token="sem-escopo")

    assert response.status_code == 403
    assert api.structure.calls == []


def test_admin_transfere_outro_admin_sem_consultar_a_arvore(api: Api) -> None:
    response = api.transfer("admin-colab", SAME_JOB)

    assert response.status_code == 200
    assert api.hierarchy.calls == []


def test_escopo_property_transfere_para_cargo_inferior_na_propria_propriedade(api: Api) -> None:
    body = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-aux-recep", "roles": ["recepcao"]}
    response = api.transfer("recep", body, token="escopo-property")

    assert response.status_code == 200


def test_escopo_property_recusa_outra_propriedade(api: Api) -> None:
    response = api.transfer("recep", SAME_JOB, token="escopo-property")

    assert response.status_code == 403
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")


def test_escopo_recusa_cargo_de_destino_que_nao_e_inferior(api: Api) -> None:
    # O cozinheiro esta abaixo do gerente de hotel, nao do gerente de recepcao.
    response = api.transfer("recep", {**NEW_JOB, "roles": ["cozinha"]}, token="escopo-property")

    assert response.status_code == 403
    assert api.roles("recep") == {"recepcao"}


def test_escopo_recusa_origem_fora_do_alcance(api: Api) -> None:
    # O usuario esta na property-2; o gerente, com escopo `property`, e da property-1.
    body = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-aux-recep", "roles": ["recepcao"]}
    response = api.transfer("recep-p2", body, token="escopo-property")

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert api.link("recep-p2") == ("property-2", "sector-reception", "jt-recep")


def test_escopo_sector_recusa_origem_em_outro_setor(api: Api) -> None:
    # O cozinheiro esta em outro setor da mesma propriedade do gerente de recepcao.
    body = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-aux-recep", "roles": ["recepcao"]}
    response = api.transfer("cozinheiro", body, token="escopo-sector")

    assert response.status_code == 403


def test_escopo_sector_recusa_outro_setor_da_mesma_propriedade(api: Api) -> None:
    body = {"propertyId": "property-1", "sectorId": "sector-kitchen", "jobTitleId": "jt-aux-recep", "roles": ["recepcao"]}
    response = api.transfer("recep", body, token="escopo-sector")

    assert response.status_code == 403


def test_escopo_sector_transfere_no_proprio_setor(api: Api) -> None:
    body = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-aux-recep", "roles": ["recepcao"]}

    assert api.transfer("recep", body, token="escopo-sector").status_code == 200


def test_escopo_sem_vinculo_de_quem_transfere_retorna_403(api: Api) -> None:
    response = api.transfer("recep", SAME_JOB, token="escopo-sem-vinculo")

    assert response.status_code == 403


def test_estrutura_recusa_quem_chama_retorna_403(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("structures.properties.read")
    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "structures.properties.read"}


# Criterio 7 e 8: dependencias indisponiveis ----------------------------------------


def test_auth_api_indisponivel_com_perfis_alterados_retorna_503_sem_mudar_nada(api: Api) -> None:
    api.invalidator.failing = True
    response = api.transfer("recep", {**NEW_JOB, "roles": ["cozinha"]})

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")
    assert api.roles("recep") == {"recepcao"}
    assert api.history("recep") == []
    [event] = api.events()
    assert event.success is False


def test_falha_da_segunda_invalidacao_nao_desfaz_a_transferencia(api: Api) -> None:
    # A primeira invalidacao, antes do commit, confirma; a segunda, depois, falha.
    def fail_after_commit(user_ids, correlation_id):
        api.invalidator.calls.append(tuple(user_ids))
        if len(api.invalidator.calls) > 1:
            raise AuthorizationCacheUnavailableError

    api.invalidator.invalidate_users = fail_after_commit  # type: ignore[method-assign]
    response = api.transfer("recep", {**NEW_JOB, "roles": ["cozinha"]})

    assert response.status_code == 200
    assert api.invalidator.calls == [("recep",), ("recep",)]
    assert api.roles("recep") == {"cozinha"}
    assert len(api.history("recep")) == 1
    [event] = api.events()
    assert event.success is True


def test_auth_api_indisponivel_sem_mudar_perfis_tambem_retorna_503(api: Api) -> None:
    api.invalidator.failing = True
    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 503
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")
    assert api.history("recep") == []


def test_estrutura_indisponivel_retorna_503_sem_mudar_o_vinculo(api: Api) -> None:
    api.structure.error = StructureUnavailableError()
    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")


def test_arvore_de_cargos_indisponivel_retorna_503_sem_mudar_o_vinculo(api: Api) -> None:
    api.hierarchy.error = StructureUnavailableError()
    response = api.transfer("recep", SAME_JOB, token="sem-escopo")

    assert response.status_code == 503
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")


# Criterio 9: auditoria ----------------------------------------------------------------


def test_transferencia_gera_evento_de_auditoria_sem_segredo(api: Api) -> None:
    api.transfer("recep", {**NEW_JOB, "roles": ["cozinha"]})

    [event] = api.events()
    assert event.success is True
    assert event.resource_type == "user"
    assert event.resource_id == "recep"
    assert event.user_id == "admin-1"
    assert event.correlation_id == "corr-1"
    assert event.metadata["previousLink"] == {
        "propertyId": "property-1",
        "sectorId": "sector-reception",
        "jobTitleId": "jt-recep",
    }
    assert event.metadata["officialLink"] == {
        "propertyId": "property-1",
        "sectorId": "sector-kitchen",
        "jobTitleId": "jt-cozinheiro",
    }
    assert event.metadata["previousRoles"] == ["recepcao"]
    assert event.metadata["roles"] == ["cozinha"]
    assert not any("token" in key.lower() for key in event.metadata)


def test_repasse_do_token_e_da_correlacao_a_estrutura(api: Api) -> None:
    api.transfer("recep", SAME_JOB)

    assert api.structure.calls[0] == "resolve:admin:corr-1"


# Criterio 10: o setor de destino passa a ter o colaborador --------------------------


def test_contagem_por_setor_mostra_o_colaborador_transferido(api: Api) -> None:
    def count() -> int:
        response = api.client.get(
            "/api/v1/users/sector-link-counts",
            params={"sectorId": "sector-reception", "propertyId": "property-2"},
            headers={"Authorization": "Bearer admin"},
        )
        assert response.status_code == 200
        items = response.json()["data"]["items"]
        return sum(item["linkedUsersCount"] for item in items)

    # `recep-p2` ja esta na Recepcao da property-2.
    assert count() == 1
    api.transfer("recep", SAME_JOB)
    assert count() == 2


# SPEC-013, historia 5: responsaveis de propriedade na transferencia (ADR-040) -----------
#
# recep e transferido da property-1 (origem) para a property-2 (destino) com SAME_JOB. O
# org-api e um duble com as respostas de cada cenario; o users-api so orquestra (pesquisa
# D5) e repassa os bloqueios com os nomes dos responsaveis que ficam (pesquisa D9).

PRIMARY_CHOICE = [{"propertyId": "property-1", "userId": "user-14"}]


def _add_managers(api: Api) -> None:
    """Responsaveis que ficam na origem: user-14 com nome e user-15 sem nome."""

    with api.factory.begin() as session:
        session.add_all(
            [
                UserModel(
                    id="user-14",
                    email="user-14@exemplo.com",
                    status="active",
                    first_name="Bruna",
                    last_name="Souza",
                ),
                UserModel(id="user-15", email="user-15@exemplo.com", status="registration_pending"),
            ]
        )


def _unchanged(api: Api) -> None:
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")
    assert api.history("recep") == []
    assert api.roles("recep") == {"recepcao"}


def test_cenario_5_2_adicional_transferido_sai_da_origem_e_entra_no_destino(api: Api) -> None:
    api.org.check_responses = [
        result(
            "transfer",
            effects=[
                {"propertyId": "property-1", "propertyName": "Sede Curitiba", "change": "ended"},
                {"propertyId": "property-2", "propertyName": "Hotel Rede Andrade Centro", "change": "added"},
            ],
        )
    ]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 200
    # Sem aviso, `warnings` e omitido (`TransferEnvelope`).
    assert set(response.json()) == {"success", "data"}
    assert api.link("recep") == ("property-2", "sector-reception", "jt-recep")
    expected = {
        "userId": "recep",
        "kind": "transfer",
        "originPropertyId": "property-1",
        "destinationPropertyId": "property-2",
        # SPEC-009, T048: o setor de destino vai nas duas chamadas (pesquisa D3).
        "destinationSectorId": "sector-reception",
        "requestedBy": "admin-1",
    }
    [check] = api.org.of("check")
    [apply] = api.org.of("apply")
    assert check.body == expected
    assert apply.body == expected
    # A chave do `apply` e o identificador da transferencia (pesquisa D5).
    [event] = api.events()
    assert apply.operation_id == event.metadata["transferId"]


def test_cenario_5_3_unico_responsavel_da_origem_retorna_409_e_nada_muda(api: Api) -> None:
    api.org.check_responses = [last_manager("property-1")]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "USER_IS_LAST_PROPERTY_MANAGER",
        "message": "O usuário é o último responsável de uma propriedade.",
        "details": {"propertyIds": ["property-1"]},
    }
    _unchanged(api)
    assert api.org.of("apply") == []
    assert api.invalidator.calls == []


def test_cenario_5_5_principal_transferido_com_o_novo_principal_conclui(api: Api) -> None:
    api.org.apply_responses = [
        result(
            "transfer",
            effects=[
                {
                    "propertyId": "property-1",
                    "propertyName": "Sede Curitiba",
                    "change": "ended",
                    "newPrimaryUserId": "user-14",
                },
                {"propertyId": "property-2", "propertyName": "Hotel Rede Andrade Centro", "change": "added"},
            ],
        )
    ]

    response = api.transfer("recep", {**SAME_JOB, "primaryManagers": PRIMARY_CHOICE})

    assert response.status_code == 200
    assert api.link("recep") == ("property-2", "sector-reception", "jt-recep")
    assert [call.body["primaryManagers"] for call in api.org.calls] == [PRIMARY_CHOICE, PRIMARY_CHOICE]


def test_cenario_5_6_principal_sem_o_novo_principal_retorna_409_com_os_que_ficam(api: Api) -> None:
    _add_managers(api)
    api.org.check_responses = [
        primary_manager(("property-1", "Sede Curitiba", ["user-14", "user-15", "user-99"]))
    ]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "USER_IS_PRIMARY_PROPERTY_MANAGER",
        "message": "O usuário é o responsável principal de uma propriedade.",
        "details": {
            "properties": [
                {
                    "propertyId": "property-1",
                    "propertyName": "Sede Curitiba",
                    # Nome da base do users-api; sem nome, so o `id` (pesquisa D9).
                    "remainingManagers": [
                        {"id": "user-14", "name": "Bruna Souza"},
                        {"id": "user-15"},
                        {"id": "user-99"},
                    ],
                }
            ]
        },
    }
    _unchanged(api)
    assert api.org.of("apply") == []


def _link_manager(api: Api) -> None:
    """user-14 com vinculo oficial na property-2, como recepcionista (research D10)."""

    with api.factory.begin() as session:
        session.add(
            UserOfficialLinkModel(
                user_id="user-14",
                property_id="property-2",
                sector_id="sector-reception",
                job_title_id="jt-recep",
            )
        )
    api.org.property_names = {"property-2": "Hotel Rede Andrade Centro"}
    api.org.job_title_names = {"jt-recep": "Recepcionista"}

def test_d10_quem_fica_traz_cargo_e_propriedade_do_vinculo_numa_chamada_de_cada(
    api: Api,
) -> None:
    _add_managers(api)
    _link_manager(api)
    api.org.check_responses = [primary_manager(("property-1", "Sede Curitiba", ["user-14", "user-15"]))]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 409
    [block] = _error(response)["details"]["properties"]
    assert block["remainingManagers"] == [
        {
            "id": "user-14",
            "name": "Bruna Souza",
            "jobTitleName": "Recepcionista",
            "linkPropertyName": "Hotel Rede Andrade Centro",
        },
        # Sem vinculo: so o identificador.
        {"id": "user-15"},
    ]
    lookups = api.org.of("lookupProperties") + api.org.of("lookupJobTitles")
    assert [(call.operation, call.body["ids"]) for call in lookups] == [
        ("lookupProperties", ["property-2"]),
        ("lookupJobTitles", ["jt-recep"]),
    ]
    assert all("authorization" not in call.headers for call in lookups)
    _unchanged(api)


def test_d10_org_api_sem_responder_as_consultas_o_409_segue_sem_cargo_e_propriedade(
    api: Api,
) -> None:
    _add_managers(api)
    _link_manager(api)
    api.org.lookups_available = False
    api.org.check_responses = [primary_manager(("property-1", "Sede Curitiba", ["user-14"]))]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 409
    [block] = _error(response)["details"]["properties"]
    assert block["remainingManagers"] == [{"id": "user-14", "name": "Bruna Souza"}]


def test_d10_sem_o_409_do_principal_as_consultas_nao_sao_feitas(api: Api) -> None:
    _add_managers(api)
    _link_manager(api)

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 200
    assert api.org.of("lookupProperties") == api.org.of("lookupJobTitles") == []


def test_d11_ultimo_responsavel_repassa_o_nome_da_propriedade(api: Api) -> None:
    api.org.check_responses = [last_manager("property-1", names={"property-1": "Sede Curitiba"})]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 409
    assert _error(response)["details"] == {
        "propertyIds": ["property-1"],
        "properties": [{"propertyId": "property-1", "propertyName": "Sede Curitiba"}],
    }
    _unchanged(api)


def test_cenario_5_7_destino_com_5_responsaveis_conclui_com_aviso(api: Api) -> None:
    warning = {
        "code": "PROPERTY_MANAGERS_LIMIT_REACHED",
        "propertyId": "property-2",
        "propertyName": "Hotel Rede Andrade Centro",
    }
    api.org.apply_responses = [
        result(
            "transfer",
            effects=[{"propertyId": "property-1", "propertyName": "Sede Curitiba", "change": "ended"}],
            warnings=[warning],
        )
    ]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 200
    body = response.json()
    # `warnings` no nivel de topo, ao lado de `data` (`TransferEnvelope`).
    assert set(body) == {"success", "data", "warnings"}
    assert body["warnings"] == [warning]
    assert body["data"]["officialLink"]["property"]["id"] == "property-2"
    assert api.link("recep") == ("property-2", "sector-reception", "jt-recep")


def test_cenario_5_7_aviso_sem_nome_da_propriedade_sai_sem_property_name(api: Api) -> None:
    api.org.apply_responses = [
        result("transfer", warnings=[{"code": "PROPERTY_MANAGERS_LIMIT_REACHED", "propertyId": "property-2"}])
    ]

    response = api.transfer("recep", SAME_JOB)

    assert response.json()["warnings"] == [
        {"code": "PROPERTY_MANAGERS_LIMIT_REACHED", "propertyId": "property-2"}
    ]


def test_cenario_5_8_novo_principal_que_nao_fica_retorna_400(api: Api) -> None:
    api.org.check_responses = [invalid_primary_managers()]
    body = {**SAME_JOB, "primaryManagers": [{"propertyId": "property-1", "userId": "user-77"}]}

    response = api.transfer("recep", body)

    assert response.status_code == 400
    assert _error(response) == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "primaryManagers"},
    }
    _unchanged(api)
    assert api.org.of("apply") == []


@pytest.mark.parametrize(
    "primary_managers",
    [
        [{"propertyId": "property-1", "userId": "user-14"}, {"propertyId": "property-1", "userId": "user-15"}],
        [{"propertyId": "property-1"}],
        [{"propertyId": "", "userId": "user-14"}],
        [{"propertyId": "property-1", "userId": "user-14", "primary": True}],
        None,
        "user-14",
    ],
    ids=["propriedade-repetida", "sem-user-id", "property-id-vazio", "campo-desconhecido", "nulo", "nao-e-lista"],
)
def test_cenario_5_8_primary_managers_invalido_no_corpo_retorna_400_sem_chamar_ninguem(
    api: Api, primary_managers
) -> None:
    response = api.transfer("recep", {**SAME_JOB, "primaryManagers": primary_managers})

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "primaryManagers"}
    assert api.structure.calls == []
    assert api.org.calls == []


def test_troca_de_setor_na_mesma_propriedade_envia_o_setor_de_destino(api: Api) -> None:
    # Troca de setor e de cargo na property-1: nenhuma responsabilidade de propriedade e
    # encerrada (pesquisa D6, FR-014), mas o usuario sai das listas de responsaveis do setor
    # de origem (SPEC-009, T048, caso 9 da historia 2).
    response = api.transfer("recep", {**NEW_JOB, "roles": ["cozinha"]})

    assert response.status_code == 200
    expected = {
        "userId": "recep",
        "kind": "transfer",
        "originPropertyId": "property-1",
        "destinationPropertyId": "property-1",
        "destinationSectorId": "sector-kitchen",
        "requestedBy": "admin-1",
    }
    assert [(call.operation, call.body) for call in api.org.calls] == [
        ("check", expected),
        ("apply", expected),
    ]


def test_troca_so_de_cargo_no_mesmo_setor_nao_consulta_os_responsaveis(api: Api) -> None:
    body = {
        "propertyId": "property-1",
        "sectorId": "sector-reception",
        "jobTitleId": "jt-aux-recep",
        "roles": ["recepcao"],
    }

    response = api.transfer("recep", body)

    assert response.status_code == 200, response.text
    assert api.org.calls == []


def test_primary_managers_na_mesma_propriedade_retorna_400(api: Api) -> None:
    # Nenhuma responsabilidade e encerrada: o usuario nao e o principal encerrado de nenhuma.
    body = {**NEW_JOB, "roles": ["cozinha"], "primaryManagers": PRIMARY_CHOICE}

    response = api.transfer("recep", body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "primaryManagers"}
    assert api.org.calls == []
    _unchanged(api)


def test_check_sem_resposta_retorna_503_e_nada_muda(api: Api) -> None:
    api.org.check_responses = [unavailable()]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    _unchanged(api)
    assert api.invalidator.calls == []


def test_apply_sem_resposta_retorna_503_e_nada_muda_no_users_api(api: Api) -> None:
    api.org.apply_responses = [unavailable()]

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    _unchanged(api)
    # A invalidacao da Auth API veio antes do `apply`; a segunda, depois do commit, nao.
    assert api.invalidator.calls == [("recep",)]
    [event] = api.events()
    assert event.success is False


def test_auth_api_indisponivel_nao_chama_apply(api: Api) -> None:
    api.invalidator.failing = True

    response = api.transfer("recep", SAME_JOB)

    assert response.status_code == 503
    assert [call.operation for call in api.org.calls] == ["check"]
    _unchanged(api)


def test_chamadas_ao_org_api_levam_a_correlacao_e_nao_o_token_do_usuario(api: Api) -> None:
    api.transfer("recep", SAME_JOB)

    assert [call.headers["x-correlation-id"] for call in api.org.calls] == ["corr-1", "corr-1"]
    assert all("authorization" not in call.headers for call in api.org.calls)


# SPEC-018: vinculo esperado (`expectedLink`) e transferencia de varios colaboradores -----
#
# O lote e uma chamada por colaborador, em sequencia, cada uma com o vinculo que a tela
# mostrou (pesquisa D1 e D2 da SPEC-018).

RECEP_LINK = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-recep"}
COZINHEIRO_LINK = {"propertyId": "property-1", "sectorId": "sector-kitchen", "jobTitleId": "jt-cozinheiro"}


def _batch_body(link: dict, **override: object) -> dict:
    """Corpo do lote: mesmo setor e mesmo cargo na property-2, com o vinculo esperado."""

    return {**link, "propertyId": "property-2", "expectedLink": link, **override}


def _assert_nothing_called(api: Api) -> None:
    """Nem Estrutura, nem a arvore de cargos, nem a Auth API, nem auditoria."""

    assert api.structure.calls == []
    assert api.hierarchy.calls == []
    assert api.org.calls == []
    assert api.invalidator.calls == []
    assert api.events() == []


def test_vinculo_esperado_igual_ao_atual_transfere(api: Api) -> None:
    response = api.transfer("recep", _batch_body(RECEP_LINK))

    assert response.status_code == 200
    assert response.json()["data"]["officialLink"]["property"]["id"] == "property-2"
    assert api.link("recep") == ("property-2", "sector-reception", "jt-recep")
    assert len(api.history("recep")) == 1


@pytest.mark.parametrize(
    "difference",
    [{"propertyId": "property-3"}, {"sectorId": "sector-kitchen"}, {"jobTitleId": "jt-aux-recep"}],
    ids=["propriedade", "setor", "cargo"],
)
def test_vinculo_esperado_diferente_retorna_409_e_nada_muda(api: Api, difference: dict) -> None:
    response = api.transfer("recep", _batch_body(RECEP_LINK, expectedLink={**RECEP_LINK, **difference}))

    assert response.status_code == 409
    assert _error(response) == {
        "code": "USER_LINK_CHANGED",
        "message": "O vínculo do usuário mudou. Atualize os dados e tente de novo.",
        "details": {},
    }
    _unchanged(api)
    _assert_nothing_called(api)


def test_vinculo_esperado_de_usuario_sem_vinculo_retorna_409(api: Api) -> None:
    response = api.transfer("sem-vinculo", _batch_body(RECEP_LINK, roles=["recepcao"]))

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_LINK_CHANGED"
    assert api.link("sem-vinculo") is None
    _assert_nothing_called(api)


def test_repetir_a_transferencia_ja_feita_retorna_same_destination_e_nao_link_changed(api: Api) -> None:
    # A nova tentativa do lote leva o vinculo antigo e reconhece quem ja foi (pesquisa D7).
    assert api.transfer("recep", _batch_body(RECEP_LINK)).status_code == 200

    response = api.transfer("recep", _batch_body(RECEP_LINK))

    assert response.status_code == 409
    assert _error(response)["code"] == "TRANSFER_SAME_DESTINATION"
    assert len(api.history("recep")) == 1
    assert len(api.events()) == 1


def test_quem_outra_pessoa_ja_levou_para_outra_propriedade_nao_e_movido_de_novo(api: Api) -> None:
    # Lote aberto com o usuario na property-1; alguem o levou para a property-2 antes.
    assert api.transfer("recep", SAME_JOB).status_code == 200
    body = {**RECEP_LINK, "sectorId": "sector-kitchen", "expectedLink": RECEP_LINK}

    response = api.transfer("recep", body)

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_LINK_CHANGED"
    assert api.link("recep") == ("property-2", "sector-reception", "jt-recep")
    assert len(api.history("recep")) == 1


def test_situacao_do_usuario_e_permissao_respondem_antes_do_vinculo_esperado(api: Api) -> None:
    stale = _batch_body(RECEP_LINK, expectedLink={**RECEP_LINK, "propertyId": "property-3"})

    assert _error(api.transfer("inativo", stale))["code"] == "USER_ALREADY_INACTIVE"
    assert _error(api.transfer("convidado", stale))["code"] == "USER_INVALID_STATE"
    assert _error(api.transfer("recep", stale, token="sem-permissao"))["code"] == "FORBIDDEN"
    # Trava do `admin`: quem nao o tem nao fica sabendo se o vinculo mudou.
    assert _error(api.transfer("admin-colab", stale, token="sem-escopo"))["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "expected_link",
    [
        None,
        {},
        {"sectorId": "sector-reception", "jobTitleId": "jt-recep"},
        {**RECEP_LINK, "sectorId": ""},
        {**RECEP_LINK, "jobTitleId": None},
        {**RECEP_LINK, "managerId": "user-20"},
        "property-1",
    ],
    ids=["nulo", "vazio", "incompleto", "id-vazio", "id-nulo", "campo-desconhecido", "nao-e-objeto"],
)
def test_vinculo_esperado_invalido_retorna_400_sem_chamar_ninguem(api: Api, expected_link: object) -> None:
    response = api.transfer("recep", _batch_body(RECEP_LINK, expectedLink=expected_link))

    assert response.status_code == 400
    # O campo e sempre `expectedLink`: `sectorId` e `jobTitleId` querem dizer o destino.
    assert _error(response) == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "expectedLink"},
    }
    _unchanged(api)
    _assert_nothing_called(api)


def test_sem_o_vinculo_esperado_a_transferencia_parte_do_vinculo_atual(api: Api) -> None:
    # Comportamento anterior a SPEC-018: vale o vinculo atual, seja qual for.
    assert api.transfer("recep", SAME_JOB).status_code == 200

    response = api.transfer("recep", RECEP_LINK)

    assert response.status_code == 200
    assert api.link("recep") == ("property-1", "sector-reception", "jt-recep")
    assert len(api.history("recep")) == 2


def _linked_ids(api: Api, property_id: str) -> list[str]:
    response = api.client.get(
        "/api/v1/users/links",
        params={"propertyId": property_id},
        headers={"Authorization": "Bearer admin"},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["pagination"]["totalItems"] == len(data["items"])
    return [item["id"] for item in data["items"]]


def test_cenario_1_6_transferidos_em_sequencia_saem_da_origem_e_entram_no_destino(api: Api) -> None:
    # FR-007, FR-011 e SC-002: um vinculo por pessoa no destino, e o anterior no historico.
    batch = {"recep": RECEP_LINK, "cozinheiro": COZINHEIRO_LINK}
    before_origin, before_target = set(_linked_ids(api, "property-1")), set(_linked_ids(api, "property-2"))
    assert batch.keys() <= before_origin

    for user_id, link in batch.items():
        # Sem `expectedLink`, a operacao de antes da SPEC-018 (teste de regressao).
        assert api.transfer(user_id, {**link, "propertyId": "property-2"}).status_code == 200

    assert set(_linked_ids(api, "property-1")) == before_origin - batch.keys()
    assert set(_linked_ids(api, "property-2")) == before_target | batch.keys()
    for user_id, link in batch.items():
        assert api.links(user_id) == 1
        assert api.link(user_id) == ("property-2", link["sectorId"], link["jobTitleId"])
        [previous] = api.history(user_id)
        assert (previous.property_id, previous.sector_id, previous.job_title_id) == tuple(link.values())


def test_cenario_1_7_um_evento_e_uma_invalidacao_do_cache_por_pessoa(api: Api) -> None:
    for user_id, link in {"recep": RECEP_LINK, "cozinheiro": COZINHEIRO_LINK}.items():
        assert api.transfer(user_id, {**link, "propertyId": "property-2"}).status_code == 200

    events = api.events()
    assert [(event.resource_id, event.success) for event in events] == [("recep", True), ("cozinheiro", True)]
    assert len({event.metadata["transferId"] for event in events}) == 2
    # Cada pessoa tem a invalidacao dela: antes da confirmacao e repetida depois do commit.
    assert api.invalidator.calls == [("recep",), ("recep",), ("cozinheiro",), ("cozinheiro",)]


@pytest.mark.parametrize("refused", ["gerente-2", "admin-colab"], ids=["cargo-igual", "admin"])
def test_cenario_2_1_recusa_de_um_nao_impede_os_demais(api: Api, refused: str) -> None:
    # Quem transfere e o gerente de recepcao, sem o `admin` (FR-006, SC-003, ADR-030).
    with api.factory.begin() as session:
        session.add(UserModel(id="gerente-2", email="gerente-2@exemplo.com", status="active"))
        session.flush()
        session.add(UserRoleModel(user_id="gerente-2", role_code="gerencia"))
        session.add(
            UserOfficialLinkModel(
                user_id="gerente-2",
                property_id="property-1",
                sector_id="sector-reception",
                job_title_id="jt-gerente-recep",
            )
        )
    refused_link = api.link(refused)
    assert refused_link is not None

    responses = []
    for user_id in ("recep", refused, "bloqueado"):
        property_id, sector_id, job_title_id = api.link(user_id)
        assert property_id == "property-1"
        body = {"propertyId": "property-2", "sectorId": sector_id, "jobTitleId": job_title_id}
        responses.append(api.transfer(user_id, body, token="sem-escopo"))

    assert [response.status_code for response in responses] == [200, 403, 200]
    assert _error(responses[1])["code"] == "FORBIDDEN"
    assert api.link(refused) == refused_link
    assert api.history(refused) == []
    assert api.link("recep")[0] == api.link("bloqueado")[0] == "property-2"
    assert [event.resource_id for event in api.events()] == ["recep", "bloqueado"]


@pytest.mark.parametrize(
    ("missing", "field_name"),
    [({"sectorId": "sector-inativo"}, "sectorId"), ({"jobTitleId": "jt-outro-setor"}, "jobTitleId")],
    ids=["setor", "cargo"],
)
def test_cenario_5_1_destino_sem_o_setor_ou_o_cargo_retorna_400_e_nada_muda(
    api: Api, missing: dict, field_name: str
) -> None:
    # O setor e o cargo do colaborador nao existem no destino (FR-004): o vinculo atual e o
    # esperado, e a recusa vem de Estrutura, com o campo.
    link = {**RECEP_LINK, **missing}
    with api.factory.begin() as session:
        current = session.get(UserOfficialLinkModel, "recep")
        current.sector_id, current.job_title_id = link["sectorId"], link["jobTitleId"]

    response = api.transfer("recep", _batch_body(link))

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field_name}
    assert api.link("recep") == tuple(link.values())
    assert api.history("recep") == []
    assert api.org.calls == []
    assert api.invalidator.calls == []
