"""`inactivateUser` do contrato de Usuarios com a revogacao pela Auth API (TASK-USER-002) e
o motivo devolvido no detalhe e na listagem (TASK-USER-007)."""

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
    get_chat_member_sync,
    get_inactivation_repository,
    get_invitation_repository,
    get_official_link_repository,
    get_permission_resolver,
    get_session_revoker,
    get_structure_directory,
    get_user_directory,
)
from users_api.application.errors import SessionRevocationUnavailableError
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.permissions import (
    USERS_INACTIVATE,
    USERS_READ,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserInactivationModel,
    UserModel,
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
            return Principal(permissions=(GrantedPermission(USERS_INACTIVATE),))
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
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    revoker: FakeRevoker
    audit: InMemoryAuditTrail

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
    app.dependency_overrides[get_chat_member_sync] = FakeChatMembers

    try:
        yield Api(TestClient(app), factory, revoker, audit)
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
        "email": "user-1@exemplo.com",
        "status": "inactive",
        "documentFileIds": [],
        "inactivationReason": REASON,
    }
    assert data["createdAt"]
    [inactivation] = api.inactivations("user-1")
    assert api.revoker.calls == [("user-1", inactivation.id, "corr-1")]
    assert api.status("user-1") == "inactive"
    assert inactivation.revoked_at is not None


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
