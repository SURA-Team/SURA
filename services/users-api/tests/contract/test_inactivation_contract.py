"""`inactivateUser` do contrato de Usuarios com a revogacao pela Auth API (TASK-USER-002) e
o motivo devolvido no detalhe e na listagem (TASK-USER-007).

Os responsaveis de propriedade (SPEC-013, ADR-040) passam pelo cliente real, com o org-api
substituido por um duble (`org_api_property_managers_double`).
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
    get_chat_member_sync,
    get_inactivation_repository,
    get_inactivation_requester_links,
    get_invitation_repository,
    get_job_title_hierarchy,
    get_official_link_repository,
    get_permission_resolver,
    get_property_managers,
    get_session_revoker,
    get_structure_directory,
    get_structure_names,
    get_user_directory,
    get_user_repository,
)
from users_api.application.errors import SessionRevocationUnavailableError
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.permissions import (
    PERSONAL_DATA_READ,
    USERS_INACTIVATE,
    USERS_READ,
    GrantedPermission,
    Principal,
)
from users_api.domain.transfer import Requester, TransferSubject
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserInactivationModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_inactivation_repository import (
    PostgresInactivationRepository,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.main import app

REASON = "Pedido de desligamento do colaborador."
USERS = [
    ("user-1", "active", "Adriana", "Almeida"),
    ("user-2", "inactive", "Bruno", "Carvalho"),
    ("user-3", "invited", None, None),
    ("user-4", "registration_pending", None, None),
    ("user-5", "invitation_expired", None, None),
    ("user-7", "blocked", "Gabriela", "Heck"),
    ("admin-1", "active", "Ana", "Admin"),
    ("admin-2", "active", "Beto", "Admin"),
]


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        if access_token == "recusado":
            raise AccessTokenRejectedError
        if access_token == "auth-fora":
            raise PermissionResolutionUnavailableError
        if access_token == "com-permissao":
            # `user_id` e quem pede a inativacao: `requestedBy` nos responsaveis (SPEC-013).
            return Principal(permissions=(GrantedPermission(USERS_INACTIVATE),), user_id="gestor-1")
        if access_token == "com-permissao-e-pessoais":
            return Principal(
                permissions=(
                    GrantedPermission(USERS_INACTIVATE),
                    GrantedPermission(PERSONAL_DATA_READ),
                ),
                user_id="gestor-1",
            )
        if access_token == "pode-ler":
            return Principal(permissions=(GrantedPermission(USERS_READ),))
        return Principal(permissions=())


class NoStructure:
    """O inativo nao tem vinculo: o detalhe e a listagem dele nao consultam Estrutura."""

    def names(self, *args, **kwargs):
        raise AssertionError("Estrutura nao deveria ser consultada")


@dataclass
class FakeRevoker:
    # Respostas da Auth API em ordem: True confirma, False fica sem confirmacao.
    answers: list[bool] = field(default_factory=list)
    calls: list[tuple[str, str, str | None]] = field(default_factory=list)

    def revoke_all(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        self.calls.append((user_id, idempotency_key, correlation_id))
        if self.answers and not self.answers.pop(0):
            raise SessionRevocationUnavailableError


@dataclass
class FakeTrava:
    """Vinculo e `admin` de quem inativa e de quem e inativado, e a arvore de cargos (ADR-030).

    Por padrao, quem inativa tem o `admin` e nao sujeita a trava.
    """

    requester_admin: bool = True
    requester_link: OfficialLinkIds | None = None
    subject_admin: bool = False
    subject_link: OfficialLinkIds | None = None
    ancestors_of_subject: tuple[str, ...] = ()

    def subject(self, user_id: str) -> TransferSubject | None:
        if user_id == "user-999":
            return None
        roles = frozenset({"admin"}) if self.subject_admin else frozenset()
        return TransferSubject(user_id, "active", self.subject_link, roles)

    def requester(self, user_id: str | None) -> Requester:
        return Requester(self.requester_link, self.requester_admin)

    def ancestors(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> tuple[str, ...]:
        return self.ancestors_of_subject


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    revoker: FakeRevoker
    audit: InMemoryAuditTrail
    org: OrgApiDouble
    trava: FakeTrava = field(default_factory=FakeTrava)

    def inactivate(self, user_id: str, body: dict | None = None, token: str = "com-permissao"):
        return self.client.post(
            f"/api/v1/users/{user_id}/inactivate",
            json={"reason": REASON} if body is None else body,
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def read(self, path: str = "", **params):
        return self.client.get(
            f"/api/v1/users{path}",
            params=params,
            headers={"Authorization": "Bearer pode-ler", "X-Correlation-ID": "corr-1"},
        )

    def status(self, user_id: str) -> str:
        with self.factory() as session:
            return session.get(UserModel, user_id).status

    def inactivations(self, user_id: str) -> list[UserInactivationModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(UserInactivationModel).where(UserInactivationModel.user_id == user_id)
                )
            )

    def make_admin(self, *user_ids: str) -> None:
        with self.factory.begin() as session:
            session.add_all(UserRoleModel(user_id=user_id, role_code="admin") for user_id in user_ids)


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
        session.add(RoleModel(code="admin", name="Administrador", protected=True))
        session.add_all(
            UserModel(id=i, email=f"{i}@exemplo.com", status=s, first_name=f, last_name=last)
            for i, s, f, last in USERS
        )

    revoker = FakeRevoker()
    audit = InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_inactivation_repository] = lambda: PostgresInactivationRepository(
        factory
    )
    app.dependency_overrides[get_session_revoker] = lambda: revoker
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_user_directory] = lambda: PostgresUserDirectory(factory)
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(factory)
    app.dependency_overrides[get_structure_directory] = lambda: NoStructure()
    org = OrgApiDouble()
    app.dependency_overrides[get_property_managers] = org.client
    app.dependency_overrides[get_structure_names] = org.structure_names
    app.dependency_overrides[get_user_repository] = lambda: PostgresUserRepository(factory)
    app.dependency_overrides[get_chat_member_sync] = FakeChatMembers
    trava = FakeTrava()
    app.dependency_overrides[get_inactivation_requester_links] = lambda: trava
    app.dependency_overrides[get_job_title_hierarchy] = lambda: trava

    try:
        yield Api(TestClient(app), factory, revoker, audit, org, trava)
    finally:
        app.dependency_overrides.clear()


def test_inativacao_responde_200_so_depois_da_revogacao(api: Api) -> None:
    response = api.inactivate("user-1")

    assert response.status_code == 200
    data = response.json()["data"]
    assert {key: data[key] for key in data if key != "createdAt"} == {
        "id": "user-1",
        "name": "Adriana Almeida",
        "firstName": "Adriana",
        "lastName": "Almeida",
        # Sem `users.personalData.read`, o e-mail sai mascarado (ADR-055, item 1).
        "maskedEmail": "u***@exemplo.com",
        "status": "inactive",
        "documentFileIds": [],
        "inactivationReason": REASON,
    }
    assert data["createdAt"]
    [inactivation] = api.inactivations("user-1")
    assert api.revoker.calls == [("user-1", inactivation.id, "corr-1")]
    assert api.status("user-1") == "inactive"
    assert inactivation.revoked_at is not None


# O e-mail na resposta (SPEC-015, research D5; ADR-055, item 1) ------------------------


def test_sem_personal_data_read_o_email_do_inativado_sai_mascarado(api: Api) -> None:
    response = api.inactivate("user-1")

    assert response.status_code == 200
    assert_matches(response.json(), "UserDetailEnvelope")
    data = response.json()["data"]
    assert data["maskedEmail"] == "u***@exemplo.com"
    assert "email" not in data
    assert "user-1@exemplo.com" not in response.text


def test_com_personal_data_read_o_email_do_inativado_sai_completo(api: Api) -> None:
    response = api.inactivate("user-1", token="com-permissao-e-pessoais")

    assert response.status_code == 200
    assert_matches(response.json(), "UserDetailEnvelope")
    data = response.json()["data"]
    assert data["email"] == "user-1@exemplo.com"
    assert "maskedEmail" not in data


def test_na_retomada_o_email_segue_a_permissao_de_quem_retoma(api: Api) -> None:
    api.revoker.answers = [False]
    assert api.inactivate("user-1", token="com-permissao-e-pessoais").status_code == 503

    response = api.inactivate("user-1")

    assert response.status_code == 200
    assert_matches(response.json(), "UserDetailEnvelope")
    assert "user-1@exemplo.com" not in response.text


@pytest.mark.parametrize("user_id", ["user-4", "user-7"])
def test_cadastro_pendente_e_bloqueado_tambem_sao_inativados(api: Api, user_id: str) -> None:
    response = api.inactivate(user_id)

    assert response.status_code == 200
    assert api.status(user_id) == "inactive"


def test_auth_api_sem_confirmar_retorna_503_e_a_inativacao_fica_pendente(api: Api) -> None:
    api.revoker.answers = [False]

    response = api.inactivate("user-1")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    # Login e renovacao ja sao negados, mas a inativacao nao foi concluida.
    assert api.status("user-1") == "inactive"
    [inactivation] = api.inactivations("user-1")
    assert inactivation.revoked_at is None


def test_repeticao_converge_com_a_mesma_chave_sem_duplicar_efeitos(api: Api) -> None:
    api.revoker.answers = [False, True]

    first = api.inactivate("user-1")
    second = api.inactivate("user-1", {"reason": "Outro motivo na repeticao."})

    assert (first.status_code, second.status_code) == (503, 200)
    [inactivation] = api.inactivations("user-1")
    assert inactivation.revoked_at is not None
    assert inactivation.reason == REASON
    assert second.json()["data"]["inactivationReason"] == REASON
    assert [key for _, key, _ in api.revoker.calls] == [inactivation.id, inactivation.id]
    assert [event.action for event in api.audit.events].count(AuditAction.USER_INACTIVATED) == 1


def test_usuario_ja_inativo_retorna_409_sem_revogar(api: Api) -> None:
    response = api.inactivate("user-2")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "USER_ALREADY_INACTIVE"
    assert api.revoker.calls == []


def test_repetir_depois_de_concluida_retorna_409(api: Api) -> None:
    assert api.inactivate("user-1").status_code == 200

    response = api.inactivate("user-1")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "USER_ALREADY_INACTIVE"
    assert len(api.revoker.calls) == 1


@pytest.mark.parametrize("user_id", ["user-3", "user-5"])
def test_convite_retorna_409_sem_alterar_nem_revogar(api: Api, user_id: str) -> None:
    before = api.status(user_id)

    response = api.inactivate(user_id)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "USER_INVALID_STATE"
    assert api.status(user_id) == before
    assert api.revoker.calls == []


def test_minimo_de_dois_admin_bloqueia_sem_alterar_nem_revogar(api: Api) -> None:
    api.make_admin("admin-1", "admin-2")

    response = api.inactivate("admin-1")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "USER_ADMIN_MINIMUM"
    assert api.status("admin-1") == "active"
    assert api.inactivations("admin-1") == []
    assert api.revoker.calls == []


def test_com_tres_admin_ativos_um_pode_ser_inativado(api: Api) -> None:
    api.make_admin("admin-1", "admin-2", "user-1")

    assert api.inactivate("admin-1").status_code == 200


def test_admin_bloqueado_nao_conta_no_minimo(api: Api) -> None:
    api.make_admin("admin-1", "admin-2", "user-7")

    assert api.inactivate("user-7").status_code == 200


@pytest.mark.parametrize(
    "body",
    [{}, {"reason": ""}, {"reason": "   "}, {"reason": REASON, "extra": 1}],
    ids=["sem-motivo", "vazio", "so-espacos", "campo-desconhecido"],
)
def test_corpo_invalido_retorna_400_sem_alterar(api: Api, body: dict) -> None:
    response = api.inactivate("user-1", body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert api.status("user-1") == "active"
    assert api.revoker.calls == []


def test_sem_permissao_retorna_403_sem_alterar(api: Api) -> None:
    response = api.inactivate("user-1", token="sem-permissao")

    assert response.status_code == 403
    assert response.json()["error"] == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para realizar esta ação.",
        "details": {"requiredPermission": "users.users.inactivate"},
    }
    assert api.status("user-1") == "active"


@pytest.mark.parametrize(("token", "status_code"), [("recusado", 401), ("auth-fora", 503)])
def test_token_recusado_ou_auth_fora_nao_altera(api: Api, token: str, status_code: int) -> None:
    response = api.inactivate("user-1", token=token)

    assert response.status_code == status_code
    assert api.status("user-1") == "active"


def test_usuario_inexistente_retorna_404(api: Api) -> None:
    response = api.inactivate("user-999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


def test_detalhe_do_inativo_devolve_o_motivo_da_inativacao(api: Api) -> None:
    assert api.inactivate("user-1").status_code == 200

    response = api.read("/user-1")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "inactive"
    assert data["inactivationReason"] == REASON


def test_inativacao_com_revogacao_pendente_ja_mostra_o_motivo(api: Api) -> None:
    api.revoker.answers = [False]
    assert api.inactivate("user-1").status_code == 503

    assert api.read("/user-1").json()["data"]["inactivationReason"] == REASON


def test_listagem_de_inativos_traz_o_motivo_so_de_quem_tem_inativacao_registrada(api: Api) -> None:
    assert api.inactivate("user-1").status_code == 200

    items = api.read(status="inactive").json()["data"]["items"]

    # O user-2 ja nasceu inativo, sem inativacao registrada: fica sem o campo.
    assert {item["id"]: item.get("inactivationReason") for item in items} == {
        "user-1": REASON,
        "user-2": None,
    }


def test_usuario_ativo_nao_traz_motivo(api: Api) -> None:
    data = api.read("/admin-1").json()["data"]

    assert data["status"] == "active"
    assert "inactivationReason" not in data


def test_auditoria_correlaciona_inativacao_e_revogacao_sem_tokens(api: Api) -> None:
    api.revoker.answers = [False, True]
    api.inactivate("user-1")
    api.inactivate("user-1")

    [inactivation] = api.inactivations("user-1")
    events = [(e.action, e.success, e.correlation_id, e.metadata) for e in api.audit.events]
    assert events == [
        (AuditAction.USER_INACTIVATED, True, "corr-1", {"inactivationId": inactivation.id, "reason": REASON}),
        (AuditAction.USER_SESSIONS_REVOKED, False, "corr-1", {"inactivationId": inactivation.id}),
        (AuditAction.USER_SESSIONS_REVOKED, True, "corr-1", {"inactivationId": inactivation.id}),
    ]
    assert all("Bearer" not in str(event) for event in api.audit.events)


# SPEC-013, historia 5: responsaveis de propriedade na inativacao (ADR-040) ----------------
#
# O org-api e um duble com as respostas de cada cenario. `check` antes de iniciar e `apply`
# com o `inactivationId` antes da revogacao (pesquisa D5); os bloqueios voltam com o mesmo
# codigo e os nomes dos responsaveis que ficam (pesquisa D9; `RN-ORG-111` e `RN-USER-85`).

PRIMARY_CHOICE = [{"propertyId": "property-1", "userId": "user-14"}]


def _add_managers(api: Api) -> None:
    """Responsaveis que ficam: user-14 com nome e user-15 sem nome."""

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


def _unchanged(api: Api, user_id: str = "user-1") -> None:
    assert api.status(user_id) == "active"
    assert api.inactivations(user_id) == []
    assert api.revoker.calls == []


def test_cenario_5_1_um_de_dois_responsaveis_e_inativado_e_sai_da_propriedade(api: Api) -> None:
    api.org.check_responses = [
        result(
            "inactivation",
            effects=[{"propertyId": "property-2", "propertyName": "Hotel Centro", "change": "ended"}],
        )
    ]

    response = api.inactivate("user-1")

    assert response.status_code == 200
    assert api.status("user-1") == "inactive"
    expected = {"userId": "user-1", "kind": "inactivation", "requestedBy": "gestor-1"}
    [check] = api.org.of("check")
    [apply] = api.org.of("apply")
    assert check.body == expected
    assert apply.body == expected
    # A chave do `apply` e a mesma `inactivationId` enviada a Auth API.
    [inactivation] = api.inactivations("user-1")
    assert apply.operation_id == inactivation.id
    assert api.revoker.calls == [("user-1", inactivation.id, "corr-1")]


def test_cenario_5_1_ultimo_responsavel_retorna_409_sem_alterar_nem_revogar(api: Api) -> None:
    api.org.check_responses = [last_manager("property-1")]

    response = api.inactivate("user-1")

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "USER_IS_LAST_PROPERTY_MANAGER",
        "message": "O usuário é o último responsável de uma propriedade.",
        "details": {"propertyIds": ["property-1"]},
    }
    _unchanged(api)
    assert api.org.of("apply") == []


def test_cenario_5_5_principal_inativado_com_o_novo_principal_conclui(api: Api) -> None:
    api.org.apply_responses = [
        result(
            "inactivation",
            effects=[
                {
                    "propertyId": "property-1",
                    "propertyName": "Hotel Lapa",
                    "change": "ended",
                    "newPrimaryUserId": "user-14",
                }
            ],
        )
    ]

    response = api.inactivate("user-1", {"reason": REASON, "primaryManagers": PRIMARY_CHOICE})

    assert response.status_code == 200
    assert api.status("user-1") == "inactive"
    assert [call.body["primaryManagers"] for call in api.org.calls] == [PRIMARY_CHOICE, PRIMARY_CHOICE]


def test_cenario_5_6_principal_sem_o_novo_principal_retorna_409_com_os_que_ficam(api: Api) -> None:
    _add_managers(api)
    api.org.check_responses = [
        primary_manager(
            ("property-1", "Hotel Lapa", ["user-14", "user-15"]),
            ("property-3", "Hotel Batel", ["user-15"]),
        )
    ]

    response = api.inactivate("user-1")

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "USER_IS_PRIMARY_PROPERTY_MANAGER",
        "message": "O usuário é o responsável principal de uma propriedade.",
        "details": {
            "properties": [
                {
                    "propertyId": "property-1",
                    "propertyName": "Hotel Lapa",
                    "remainingManagers": [{"id": "user-14", "name": "Bruna Souza"}, {"id": "user-15"}],
                },
                {
                    "propertyId": "property-3",
                    "propertyName": "Hotel Batel",
                    "remainingManagers": [{"id": "user-15"}],
                },
            ]
        },
    }
    _unchanged(api)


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

def test_d10_quem_fica_traz_cargo_e_propriedade_do_vinculo(api: Api) -> None:
    _add_managers(api)
    _link_manager(api)
    api.org.check_responses = [
        primary_manager(
            ("property-1", "Hotel Lapa", ["user-14", "user-15"]),
            ("property-3", "Hotel Batel", ["user-14"]),
        )
    ]

    response = api.inactivate("user-1")

    assert response.status_code == 409
    linked = {
        "id": "user-14",
        "name": "Bruna Souza",
        "jobTitleName": "Recepcionista",
        "linkPropertyName": "Hotel Rede Andrade Centro",
    }
    blocks = response.json()["error"]["details"]["properties"]
    assert [block["remainingManagers"] for block in blocks] == [[linked, {"id": "user-15"}], [linked]]
    # Uma consulta de cada, mesmo com a pessoa em duas propriedades.
    assert len(api.org.of("lookupProperties")) == len(api.org.of("lookupJobTitles")) == 1
    _unchanged(api)


def test_d10_org_api_sem_responder_as_consultas_o_409_segue_sem_cargo_e_propriedade(
    api: Api,
) -> None:
    _add_managers(api)
    _link_manager(api)
    api.org.lookups_available = False
    api.org.check_responses = [primary_manager(("property-1", "Hotel Lapa", ["user-14"]))]

    response = api.inactivate("user-1")

    assert response.status_code == 409
    [block] = response.json()["error"]["details"]["properties"]
    assert block["remainingManagers"] == [{"id": "user-14", "name": "Bruna Souza"}]


def test_d11_ultimo_responsavel_repassa_o_nome_da_propriedade(api: Api) -> None:
    api.org.check_responses = [last_manager("property-1", names={"property-1": "Hotel Lapa"})]

    response = api.inactivate("user-1")

    assert response.status_code == 409
    assert response.json()["error"]["details"] == {
        "propertyIds": ["property-1"],
        "properties": [{"propertyId": "property-1", "propertyName": "Hotel Lapa"}],
    }
    _unchanged(api)


def test_cenario_5_8_novo_principal_que_nao_fica_retorna_400_sem_alterar(api: Api) -> None:
    api.org.check_responses = [invalid_primary_managers()]
    body = {"reason": REASON, "primaryManagers": [{"propertyId": "property-1", "userId": "user-77"}]}

    response = api.inactivate("user-1", body)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "primaryManagers"}
    _unchanged(api)


@pytest.mark.parametrize(
    "primary_managers",
    [
        [{"propertyId": "property-1", "userId": "user-14"}, {"propertyId": "property-1", "userId": "user-15"}],
        [{"userId": "user-14"}],
        [{"propertyId": "property-1", "userId": ""}],
        [{"propertyId": "property-1", "userId": "user-14", "extra": 1}],
        None,
    ],
    ids=["propriedade-repetida", "sem-property-id", "user-id-vazio", "campo-desconhecido", "nulo"],
)
def test_cenario_5_8_primary_managers_invalido_no_corpo_retorna_400_sem_chamar_o_org_api(
    api: Api, primary_managers
) -> None:
    response = api.inactivate("user-1", {"reason": REASON, "primaryManagers": primary_managers})

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "primaryManagers"}
    assert api.org.calls == []
    _unchanged(api)


def test_check_sem_resposta_retorna_503_sem_alterar_nem_revogar(api: Api) -> None:
    api.org.check_responses = [unavailable()]

    response = api.inactivate("user-1")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    _unchanged(api)


def test_apply_sem_resposta_retorna_503_e_a_retomada_usa_a_mesma_chave(api: Api) -> None:
    api.org.apply_responses = [unavailable()]

    first = api.inactivate("user-1")

    assert first.status_code == 503
    assert first.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    # Ja iniciada: login e renovacao negados, mas a revogacao nao foi pedida.
    assert api.status("user-1") == "inactive"
    [inactivation] = api.inactivations("user-1")
    assert inactivation.revoked_at is None
    assert api.revoker.calls == []

    second = api.inactivate("user-1")

    assert second.status_code == 200
    # A retomada nao consulta de novo: repete o `apply` com a mesma chave (pesquisa D5).
    assert [call.operation for call in api.org.calls] == ["check", "apply", "apply"]
    assert {call.operation_id for call in api.org.of("apply")} == {inactivation.id}
    assert api.revoker.calls == [("user-1", inactivation.id, "corr-1")]


def test_recusa_local_vem_antes_do_org_api(api: Api) -> None:
    # Ja inativo, convite e usuario inexistente: o users-api recusa sem consultar Estrutura.
    for user_id in ("user-2", "user-3", "user-999"):
        assert api.inactivate(user_id).status_code in {404, 409}

    assert api.org.calls == []


# Travas do ADR-030 (TASK-USER-002): valem mesmo com a permissao sem escopo ---------------

GESTOR = OfficialLinkIds("property-1", "sector-1", "job-title-gestor")
COLABORADOR = OfficialLinkIds("property-1", "sector-1", "job-title-colaborador")


def _sem_admin(api: Api, *, subject_link=COLABORADOR, ancestors=("job-title-gestor",)) -> None:
    api.trava.requester_admin = False
    api.trava.requester_link = GESTOR
    api.trava.subject_link = subject_link
    api.trava.ancestors_of_subject = ancestors


def test_sem_admin_inativa_quem_tem_cargo_abaixo(api: Api) -> None:
    _sem_admin(api)

    response = api.inactivate("user-1")

    assert response.status_code == 200
    assert api.status("user-1") == "inactive"


def test_sem_admin_nao_inativa_quem_tem_o_mesmo_cargo_ou_um_cargo_acima(api: Api) -> None:
    _sem_admin(api, ancestors=("job-title-diretor",))

    response = api.inactivate("user-1")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert api.status("user-1") == "active"
    assert api.inactivations("user-1") == []
    assert api.revoker.calls == []


def test_sem_admin_e_sem_vinculo_oficial_nao_inativa(api: Api) -> None:
    _sem_admin(api)
    api.trava.requester_link = None

    response = api.inactivate("user-1")

    assert response.status_code == 403
    assert api.status("user-1") == "active"
    assert api.revoker.calls == []


def test_usuario_admin_so_e_inativado_por_quem_tambem_tem_o_admin(api: Api) -> None:
    api.make_admin("admin-1", "admin-2", "user-1")
    _sem_admin(api)
    api.trava.subject_admin = True

    response = api.inactivate("user-1")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert api.status("user-1") == "active"
    assert api.revoker.calls == []


def test_admin_nao_esta_sujeito_a_trava_de_cargo(api: Api) -> None:
    api.trava.requester_link = None
    api.trava.subject_link = None

    response = api.inactivate("user-1")

    assert response.status_code == 200
