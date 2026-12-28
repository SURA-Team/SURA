"""`reactivateUser` do contrato de Usuarios (SPEC-016, T024 e T035; ADR-056).

Estrutura Organizacional, Auth API e Chat sao dubles. As respostas de sucesso sao
conferidas contra `ReactivationEnvelope` e `UserDetailEnvelope` do contrato oficial.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openapi_support import assert_matches
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_chat_member_sync,
    get_invitation_repository,
    get_job_title_hierarchy,
    get_official_link_repository,
    get_permission_resolver,
    get_reactivation_repository,
    get_structure_directory,
    get_temporary_password_issuer,
    get_user_directory,
)
from users_api.application.errors import (
    InvalidFieldError,
    TemporaryPasswordUnavailableError,
)
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.domain.permissions import (
    USERS_REACTIVATE,
    USERS_READ,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    RoleModel,
    UserInactivationModel,
    UserModel,
    UserOfficialLinkModel,
    UserReactivationModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_reactivation_repository import (
    PostgresReactivationRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.main import app

OLD_LINK = ("property-1", "sector-recepcao", "jt-recep")
BATEL = {
    "propertyId": "property-2",
    "sectorId": "sector-governanca",
    "jobTitleId": "camareira",
}
NAMES = {
    "property-1": "Sede Curitiba",
    "sector-recepcao": "Recepção",
    "jt-recep": "Recepcionista",
    "property-2": "Hotel Batel",
    "sector-governanca": "Governança",
    "camareira": "Camareira",
    "sem-perfil": "Sem perfil",
    "diretoria": "Diretoria",
}
# Massa dos casos de teste; o token e o nome da pessoa.
PEOPLE = {
    "reativador": (GrantedPermission(USERS_REACTIVATE), GrantedPermission(USERS_READ)),
    "leitor": (GrantedPermission(USERS_READ),),
    "com-escopo": (GrantedPermission(USERS_REACTIVATE, "property"),),
}


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        return Principal(PEOPLE.get(access_token, ()), user_id=access_token)


@dataclass
class FakeStructure:
    error: Exception | None = None
    calls: int = 0

    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return OfficialLinkNames(
            *(NamedRef(i, NAMES[i]) for i in (property_id, sector_id, job_title_id))
        )

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        return LinkNames(
            *({i: NAMES[i] for i in ids} for ids in (property_ids, sector_ids, job_title_ids))
        )


@dataclass
class FakeIssuer:
    failing: bool = False
    calls: list[tuple[str, str, str | None]] = field(default_factory=list)

    def issue(self, user_id, idempotency_key, correlation_id, purpose=None) -> datetime:
        self.calls.append((user_id, idempotency_key, purpose))
        if self.failing:
            raise TemporaryPasswordUnavailableError
        return datetime.now(UTC) + timedelta(hours=24)


class FakeChat:
    def sync(self, state, correlation_id: str | None) -> None:
        pass


class NoHierarchy:
    def ancestors(self, job_title_id, access_token, correlation_id):
        raise AssertionError("a reativacao nao consulta a arvore de cargos (cenario 2.5)")


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: FakeStructure
    issuer: FakeIssuer
    audit: InMemoryAuditTrail

    def reactivate(
        self,
        user_id: str = "fabio",
        *,
        person: str | None = "reativador",
        key: str | None = "chave-1",
        body: Any = None,
        query: str = "",
    ):
        headers = {"X-Correlation-ID": "corr-1"}
        if person is not None:
            headers["Authorization"] = f"Bearer {person}"
        if key is not None:
            headers["Idempotency-Key"] = key
        return self.client.post(
            f"/api/v1/users/{user_id}/reactivate{query}",
            json={"officialLink": BATEL} if body is None else body,
            headers=headers,
        )

    def get(self, user_id: str):
        return self.client.get(
            f"/api/v1/users/{user_id}", headers={"Authorization": "Bearer reativador"}
        )

    def state(self, user_id: str = "fabio") -> tuple:
        with self.factory() as session:
            link = session.get(UserOfficialLinkModel, user_id)
            roles = select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id)
            return (
                session.get(UserModel, user_id).status,
                (link.property_id, link.sector_id, link.job_title_id),
                set(session.scalars(roles)),
            )

    def reactivations(self) -> int:
        with self.factory() as session:
            return len(list(session.scalars(select(UserReactivationModel))))


BEFORE = ("inactive", OLD_LINK, {"recepcao", "admin"})


@pytest.fixture
def api() -> Iterator[Api]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    inactivated_at = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="admin", name="Administrador", protected=True),
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="governanca", name="Governança", protected=False),
                UserModel(
                    id="fabio",
                    email="fabio@exemplo.com",
                    status="inactive",
                    first_name="Fábio",
                    last_name="Souza",
                    cpf="52998224725",
                    phone="41999990000",
                ),
                UserModel(id="sem-cadastro", email="sem@exemplo.com", status="inactive"),
                UserModel(id="adriana", email="adriana@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add_all(
            [
                *(UserRoleModel(user_id="fabio", role_code=r) for r in ("recepcao", "admin")),
                UserRoleModel(user_id="adriana", role_code="recepcao"),
                *(
                    UserOfficialLinkModel(
                        user_id=user_id,
                        property_id=OLD_LINK[0],
                        sector_id=OLD_LINK[1],
                        job_title_id=OLD_LINK[2],
                    )
                    for user_id in ("fabio", "adriana")
                ),
                UserInactivationModel(
                    id="inativacao-1",
                    user_id="fabio",
                    reason="Desligamento",
                    requested_at=inactivated_at,
                    revoked_at=inactivated_at,
                ),
                JobTitleRoleModel(job_title_id="camareira", role_code="governanca"),
                JobTitleRoleModel(job_title_id="diretoria", role_code="governanca"),
            ]
        )

    structure, issuer, audit = FakeStructure(), FakeIssuer(), InMemoryAuditTrail()
    app.dependency_overrides |= {
        get_permission_resolver: lambda: FakeResolver(),
        get_reactivation_repository: lambda: PostgresReactivationRepository(factory),
        get_user_directory: lambda: PostgresUserDirectory(factory),
        get_invitation_repository: lambda: PostgresInvitationRepository(factory),
        get_official_link_repository: lambda: PostgresOfficialLinkRepository(factory),
        get_structure_directory: lambda: structure,
        get_temporary_password_issuer: lambda: issuer,
        get_chat_member_sync: lambda: FakeChat(),
        get_job_title_hierarchy: lambda: NoHierarchy(),
        get_audit_trail: lambda: audit,
    }

    try:
        yield Api(TestClient(app), factory, structure, issuer, audit)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    body = response.json()
    assert_matches(body, "Error")
    return body["error"]


# Historia 1 ------------------------------------------------------------------------------


def test_cenario_1_1_reativa_com_o_novo_vinculo_sem_dados_pessoais(api: Api) -> None:
    response = api.reactivate()

    assert response.status_code == 200
    body = response.json()
    assert_matches(body, "ReactivationEnvelope")
    data = body["data"]
    assert data.pop("reactivatedAt").endswith("Z")
    assert data == {
        "id": "fabio",
        "name": "Fábio Souza",
        "status": "active",
        "officialLink": {
            "property": {"id": "property-2", "name": "Hotel Batel"},
            "sector": {"id": "sector-governanca", "name": "Governança"},
            "jobTitle": {"id": "camareira", "name": "Camareira"},
        },
    }
    assert [purpose for _, _, purpose in api.issuer.calls] == ["reactivation"]


def test_cenario_1_1_depois_get_user_mostra_ativo_e_so_o_vinculo_novo(api: Api) -> None:
    before = api.get("fabio").json()["data"]
    assert before["status"] == "inactive" and "officialLink" not in before

    link = api.reactivate().json()["data"]["officialLink"]

    response = api.get("fabio")
    assert_matches(response.json(), "UserDetailEnvelope")
    after = response.json()["data"]
    assert (after["status"], after["officialLink"]) == ("active", link)
    assert "inactivationReason" not in after


def test_cenario_1_5_sem_autocadastro_concluido_volta_com_o_cadastro_pendente(api: Api) -> None:
    """ADR-056, item 2 (revisao de 2026-12-14)."""

    response = api.reactivate("sem-cadastro")

    assert response.status_code == 200
    assert_matches(response.json(), "ReactivationEnvelope")
    data = response.json()["data"]
    assert data["status"] == "registration_pending"
    assert "name" not in data
    assert api.reactivate("sem-cadastro").json() == response.json()

    detail = api.get("sem-cadastro").json()
    assert_matches(detail, "UserDetailEnvelope")
    assert (detail["data"]["status"], detail["data"]["officialLink"]) == (
        "registration_pending",
        data["officialLink"],
    )


# Historia 2 ------------------------------------------------------------------------------


def test_cenario_2_1_usuario_ativo_responde_409_sem_chamar_a_auth_api(api: Api) -> None:
    before = api.state("adriana")

    response = api.reactivate("adriana")

    assert response.status_code == 409
    assert _error(response) == {
        "code": "USER_INVALID_STATE",
        "message": "Esta ação não está disponível para a situação atual do usuário.",
        "details": {},
    }
    assert api.state("adriana") == before
    assert (api.issuer.calls, api.structure.calls, api.reactivations()) == ([], 0, 0)


def test_cenario_2_1_inativacao_nao_concluida_responde_409_ate_concluir(api: Api) -> None:
    """Sem a revogacao confirmada, a pessoa ainda pode ser responsavel de propriedade
    (RN-ORG-112; research D15)."""

    with api.factory.begin() as session:
        session.get(UserInactivationModel, "inativacao-1").revoked_at = None
    before = api.state("fabio")

    response = api.reactivate("fabio")

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"
    assert api.state("fabio") == before
    assert (api.issuer.calls, api.structure.calls, api.reactivations()) == ([], 0, 0)

    with api.factory.begin() as session:
        session.get(UserInactivationModel, "inativacao-1").revoked_at = datetime.now(UTC)

    assert api.reactivate("fabio").status_code == 200


@pytest.mark.parametrize(
    ("body", "key", "expected"),
    [
        ({}, "chave-1", "officialLink"),
        ({"officialLink": None}, "chave-1", "officialLink"),
        ({"officialLink": BATEL, "roles": ["admin"]}, "chave-1", "roles"),
        ({"officialLink": BATEL | {"managerId": "x"}}, "chave-1", "managerId"),
        ({"officialLink": {"sectorId": "s", "jobTitleId": "j"}}, "chave-1", "propertyId"),
        ({"officialLink": {"propertyId": "p", "jobTitleId": "j"}}, "chave-1", "sectorId"),
        ({"officialLink": {"propertyId": "p", "sectorId": "s"}}, "chave-1", "jobTitleId"),
        ({"officialLink": BATEL}, None, "Idempotency-Key"),
        ({"officialLink": BATEL}, "", "Idempotency-Key"),
        ({"officialLink": BATEL}, "k" * 256, "Idempotency-Key"),
    ],
    ids=[
        "sem-vinculo",
        "vinculo-nulo",
        "campo-desconhecido",
        "campo-desconhecido-no-vinculo",
        "sem-propriedade",
        "sem-setor",
        "sem-cargo",
        "sem-chave",
        "chave-vazia",
        "chave-longa",
    ],
)
def test_cenario_2_2_corpo_ou_chave_invalidos_respondem_400(
    api: Api, body: dict, key: str | None, expected: str
) -> None:
    response = api.reactivate(body=body, key=key)

    assert response.status_code == 400
    error = _error(response)
    assert (error["code"], error["details"]) == ("VALIDATION_ERROR", {"field": expected})
    assert api.state() == BEFORE
    assert api.structure.calls == 0


@pytest.mark.parametrize("field_name", ["propertyId", "sectorId", "jobTitleId"])
def test_cenario_2_2_vinculo_recusado_em_estrutura_responde_400(api: Api, field_name: str) -> None:
    """RN-USER-88 a RN-USER-95: propriedade inativa, setor fora do tipo e cargo de outro setor."""

    api.structure.error = InvalidFieldError(field_name)

    response = api.reactivate()

    assert response.status_code == 400
    error = _error(response)
    assert (error["code"], error["details"]) == ("VALIDATION_ERROR", {"field": field_name})
    assert api.state() == BEFORE
    assert (api.issuer.calls, api.reactivations()) == ([], 0)


def test_cenario_2_2_cargo_sem_perfil_responde_409(api: Api) -> None:
    response = api.reactivate(body={"officialLink": BATEL | {"jobTitleId": "sem-perfil"}})

    assert response.status_code == 409
    assert _error(response) == {
        "code": "JOB_TITLE_WITHOUT_ROLES",
        "message": "O cargo não tem perfil de acesso vinculado.",
        "details": {},
    }
    assert api.state() == BEFORE
    assert api.issuer.calls == []


def test_cenario_2_2_parametro_de_consulta_desconhecido_responde_400(api: Api) -> None:
    response = api.reactivate(query="?force=true")

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "force"}
    assert api.state() == BEFORE


@pytest.mark.parametrize("person", ["leitor", "com-escopo"])
def test_cenario_2_3_sem_a_permissao_sem_escopo_responde_403(api: Api, person: str) -> None:
    """ADR-019: com a permissao exigida. Vale antes da validacao do corpo e da chave."""

    for response in (api.reactivate(person=person), api.reactivate(person=person, body={}, key=None)):
        assert response.status_code == 403
        error = _error(response)
        assert error["code"] == "FORBIDDEN"
        assert error["details"] == {"requiredPermission": "users.users.reactivate"}

    assert api.state() == BEFORE
    assert api.issuer.calls == []
    assert {event.action for event in api.audit.events} == {AuditAction.ACCESS_FORBIDDEN}


def test_cenario_2_3_sem_token_responde_401(api: Api) -> None:
    response = api.reactivate(person=None)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_cenario_2_3_usuario_inexistente_responde_404(api: Api) -> None:
    response = api.reactivate("nao-existe")

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


def test_cenario_2_3_sem_a_leitura_de_estrutura_responde_403_com_a_permissao_dela(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("org.sectors.read")

    response = api.reactivate()

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "org.sectors.read"}
    assert api.state() == BEFORE


def test_cenario_2_4_dependencia_fora_responde_503_e_a_repeticao_conclui(api: Api) -> None:
    api.structure.error = StructureUnavailableError()
    assert api.reactivate().status_code == 503
    assert api.reactivations() == 0

    api.structure.error = None
    api.issuer.failing = True
    response = api.reactivate()
    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.state() == BEFORE

    api.issuer.failing = False
    first = api.reactivate()
    again = api.reactivate()

    assert first.status_code == again.status_code == 200
    assert again.json() == first.json()
    assert len({key for _, key, _ in api.issuer.calls}) == 1
    assert len(api.issuer.calls) == 2


def test_cenario_2_4_mesma_chave_com_outro_vinculo_responde_409(api: Api) -> None:
    api.reactivate()
    concluded = api.state()

    response = api.reactivate(body={"officialLink": BATEL | {"jobTitleId": "diretoria"}})

    assert response.status_code == 409
    assert _error(response) == {
        "code": "IDEMPOTENCY_KEY_REUSED",
        "message": "Esta solicitação já foi feita com outros dados.",
        "details": {},
    }
    assert api.state() == concluded


def test_cenario_2_5_sem_vinculo_proprio_reativa_para_cargo_acima_em_outra_propriedade(
    api: Api,
) -> None:
    """ADR-056, item 6: `NoHierarchy` falha o teste se a arvore de cargos for consultada."""

    response = api.reactivate(body={"officialLink": BATEL | {"jobTitleId": "diretoria"}})

    assert response.status_code == 200
    assert response.json()["data"]["officialLink"]["jobTitle"]["id"] == "diretoria"


# Historia 3 ------------------------------------------------------------------------------


@pytest.mark.parametrize("method", ["PATCH", "PUT"])
@pytest.mark.parametrize("user_id", ["adriana", "fabio"])
def test_cenario_3_3_os_dados_de_outro_usuario_nao_sao_editados(
    api: Api, method: str, user_id: str
) -> None:
    """ADR-034 e FR-012: `/users/{id}` so tem `GET`, para o ativo e para o inativo."""

    before = api.get(user_id).json()

    response = api.client.request(
        method,
        f"/api/v1/users/{user_id}",
        json={"firstName": "Outro", "cpf": "11144477735", "email": "outro@exemplo.com"},
        headers={"Authorization": "Bearer reativador", "If-Match": '"v1"'},
    )

    assert response.status_code == 405
    assert api.get(user_id).json() == before
