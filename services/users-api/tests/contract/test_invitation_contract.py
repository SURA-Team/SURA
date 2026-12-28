"""`inviteUser` do contrato de Usuarios (TASK-USER-005, parte 1: envio do convite)."""

from __future__ import annotations

import smtplib
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from openapi_support import assert_matches
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_official_link_repository,
    get_permission_resolver,
    get_structure_directory,
    get_temporary_password_issuer,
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
from users_api.domain.invitation import NamedRef, OfficialLinkNames
from users_api.domain.permissions import (
    INVITATIONS_CREATE,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    InvitationSendModel,
    JobTitleRoleModel,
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
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.main import app

PATH = "/api/v1/users/invitations"
# O servico compara com a data atual em UTC.
TODAY = datetime.now(UTC).date()
EXPIRES = datetime(2030, 1, 2, 13, 0, tzinfo=UTC)
LINK = {"propertyId": "property-1", "sectorId": "sector-reception", "jobTitleId": "jt-recep"}


def _body(email: str = "nova@exemplo.com", **overrides) -> dict:
    return {"email": email, "officialLink": dict(LINK), "admissionDate": "2026-10-05"} | overrides


class FakeResolver:
    """Por token: `pode-convidar`, `com-escopo` (so condicional) e qualquer outro sem nada."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        if access_token == "pode-convidar":
            return Principal((GrantedPermission(INVITATIONS_CREATE),), user_id="user-admin")
        if access_token == "com-escopo":
            return Principal((GrantedPermission(INVITATIONS_CREATE, "property"),), user_id="user-gestor")
        return Principal(())


@dataclass
class FakeStructure:
    error: Exception | None = None
    calls: list[tuple[str, str, str, str, str | None]] = field(default_factory=list)

    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        self.calls.append((property_id, sector_id, job_title_id, access_token, correlation_id))
        if self.error is not None:
            raise self.error
        return OfficialLinkNames(
            NamedRef(property_id, "Sede Curitiba"),
            NamedRef(sector_id, "Recepção"),
            NamedRef(job_title_id, "Recepcionista"),
        )


@dataclass
class FakeIssuer:
    failing: bool = False
    calls: list[tuple[str, str]] = field(default_factory=list)

    def issue(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> datetime:
        self.calls.append((user_id, idempotency_key))
        if self.failing:
            raise TemporaryPasswordUnavailableError
        return EXPIRES


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: FakeStructure
    issuer: FakeIssuer
    audit: InMemoryAuditTrail

    def invite(self, body: dict | None = None, token: str = "pode-convidar"):
        return self.client.post(
            PATH,
            json=body if body is not None else _body(),
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def user(self, email: str) -> UserModel | None:
        with self.factory() as session:
            return session.scalar(select(UserModel).where(UserModel.email == email))

    def count(self, model) -> int:
        with self.factory() as session:
            return len(list(session.scalars(select(model))))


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
                RoleModel(code="recepcao", name="Recepção", protected=False),
                UserModel(
                    id="user-admin",
                    email="ana.prado@exemplo.com",
                    status="active",
                    first_name="Ana",
                    last_name="Prado",
                ),
                UserModel(id="user-ativo", email="ativo@exemplo.com", status="active"),
                UserModel(id="user-pend", email="pendente@exemplo.com", status="registration_pending"),
                UserModel(id="user-bloq", email="bloqueado@exemplo.com", status="blocked"),
                UserModel(id="user-inat", email="inativo@exemplo.com", status="inactive"),
                UserModel(id="user-conv", email="convidado@exemplo.com", status="invited"),
                UserModel(id="user-exp", email="expirado@exemplo.com", status="invitation_expired"),
                UserModel(id="user-canc", email="cancelado@exemplo.com", status="invitation_cancelled"),
            ]
        )
        session.flush()
        session.add(JobTitleRoleModel(job_title_id="jt-recep", role_code="recepcao"))

    structure, issuer, audit = FakeStructure(), FakeIssuer(), InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(factory)
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_structure_directory] = lambda: structure
    app.dependency_overrides[get_temporary_password_issuer] = lambda: issuer
    app.dependency_overrides[get_audit_trail] = lambda: audit

    try:
        yield Api(TestClient(app), factory, structure, issuer, audit)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


# Criterio 1 --------------------------------------------------------------------------


def test_convite_valido_registra_o_convidado_com_vinculo_e_perfis_do_cargo(api: Api) -> None:
    response = api.invite()

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["status"] == "invited"
    assert data["email"] == "nova@exemplo.com"
    assert data["officialLink"] == {
        "property": {"id": "property-1", "name": "Sede Curitiba"},
        "sector": {"id": "sector-reception", "name": "Recepção"},
        "jobTitle": {"id": "jt-recep", "name": "Recepcionista"},
    }
    assert data["admissionDate"] == "2026-10-05"
    assert data["invitation"]["invitedBy"] == {"id": "user-admin", "name": "Ana Prado"}
    assert data["invitation"]["expiresAt"] == "2030-01-02T13:00:00Z"
    assert data["documentFileIds"] == []

    user = api.user("nova@exemplo.com")
    with api.factory() as session:
        link = session.get(UserOfficialLinkModel, user.id)
        roles = list(session.scalars(select(UserRoleModel.role_code).where(UserRoleModel.user_id == user.id)))
    assert (link.property_id, link.sector_id, link.job_title_id) == ("property-1", "sector-reception", "jt-recep")
    assert roles == ["recepcao"]
    # Aciona a emissao da senha temporaria; a Auth API envia o e-mail unico do convite, e o
    # convite e apresentado como enviado com a confirmacao dela (TASK-USER-020).
    [(issued_for, key)] = api.issuer.calls
    assert issued_for == user.id and key


def test_convite_nao_envia_e_mail_pelo_servico_de_usuarios(
    api: Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    # TASK-USER-020: o e-mail unico do convite e da Auth API (ADR-026).
    def no_smtp(*args, **kwargs):
        raise AssertionError("o Servico de Usuarios nao envia e-mail no convite")

    monkeypatch.setattr(smtplib, "SMTP", no_smtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", no_smtp)

    assert api.invite().status_code == 201


def test_email_e_normalizado(api: Api) -> None:
    api.invite(_body("  NOVA@Exemplo.COM "))

    assert api.user("nova@exemplo.com") is not None


def test_quem_convida_sem_nome_aparece_pelo_email(api: Api) -> None:
    with api.factory.begin() as session:
        admin = session.get(UserModel, "user-admin")
        admin.first_name = admin.last_name = None

    data = api.invite().json()["data"]

    assert data["invitation"]["invitedBy"] == {"id": "user-admin", "name": "ana.prado@exemplo.com"}


def test_convite_sem_personal_data_read_devolve_o_email_completo(api: Api) -> None:
    # ADR-055, item 6: quem convida ve o e-mail que ele mesmo informou.
    body = api.invite().json()

    assert_matches(body, "UserEnvelope")
    assert body["data"]["email"] == "nova@exemplo.com"
    assert "maskedEmail" not in body["data"]


# Criterios 2 a 5 ---------------------------------------------------------------------


@pytest.mark.parametrize("missing", ["email", "officialLink", "admissionDate"])
def test_campo_obrigatorio_ausente_retorna_400(api: Api, missing: str) -> None:
    body = _body()
    del body[missing]

    response = api.invite(body)

    assert response.status_code == 400
    assert _error(response) == _error(response) | {"code": "VALIDATION_ERROR", "details": {"field": missing}}


@pytest.mark.parametrize("missing", ["propertyId", "sectorId", "jobTitleId"])
def test_vinculo_incompleto_retorna_400(api: Api, missing: str) -> None:
    body = _body()
    del body["officialLink"][missing]

    response = api.invite(body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": missing}


@pytest.mark.parametrize("field_name", ["propertyId", "sectorId", "jobTitleId"])
def test_vinculo_incompativel_em_estrutura_retorna_400(api: Api, field_name: str) -> None:
    api.structure.error = InvalidFieldError(field_name)

    response = api.invite()

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field_name}
    assert api.user("nova@exemplo.com") is None


@pytest.mark.parametrize(
    "admission",
    ["1999-12-31", (TODAY + timedelta(days=1)).isoformat(), "05/10/2026"],
    ids=["antes-de-2000", "futura", "formato"],
)
def test_data_de_admissao_fora_do_intervalo_retorna_400(api: Api, admission: str) -> None:
    response = api.invite(_body(admissionDate=admission))

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "admissionDate"}
    assert api.structure.calls == []


@pytest.mark.parametrize("admission", ["2000-01-01", TODAY.isoformat()], ids=["limite-inferior", "hoje"])
def test_limites_da_data_de_admissao_sao_aceitos(api: Api, admission: str) -> None:
    assert api.invite(_body(admissionDate=admission)).status_code == 201


@pytest.mark.parametrize("extra", ["password", "manager", "name"])
def test_campo_de_senha_gestor_ou_nome_retorna_400(api: Api, extra: str) -> None:
    response = api.invite(_body(**{extra: "x"}))

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"


def test_email_invalido_retorna_400(api: Api) -> None:
    response = api.invite(_body("sem-arroba"))

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "email"}


# Criterio 8 (e o fail closed do escopo, criterios 6 e 7 pendentes) -----------------


@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_sem_permissao_irrestrita_retorna_403(api: Api, token: str) -> None:
    response = api.invite(token=token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.invitations.create"}
    assert api.user("nova@exemplo.com") is None


def test_estrutura_recusa_quem_chama_retorna_403(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("structures.sectors.read")

    response = api.invite()

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "structures.sectors.read"}


# Criterio 9 --------------------------------------------------------------------------


def test_cargo_sem_perfil_retorna_409_sem_registrar(api: Api) -> None:
    body = _body()
    body["officialLink"]["jobTitleId"] = "jt-sem-perfil"

    response = api.invite(body)

    assert response.status_code == 409
    assert _error(response)["code"] == "JOB_TITLE_WITHOUT_ROLES"
    assert api.user("nova@exemplo.com") is None
    assert len(api.structure.calls) == 1


def test_cargo_inexistente_retorna_400_antes_do_409_sem_perfil(api: Api) -> None:
    # Cargo que a Estrutura nao conhece tambem nao tem perfil: vale o 400 (TASK-INFRA-019).
    api.structure.error = InvalidFieldError("jobTitleId")
    body = _body()
    body["officialLink"]["jobTitleId"] = "jt-inexistente"

    response = api.invite(body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "jobTitleId"}
    assert api.user("nova@exemplo.com") is None


# Criterios 10 a 12 -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("email", "code"),
    [
        ("ativo@exemplo.com", "USER_EMAIL_ALREADY_IN_USE"),
        ("pendente@exemplo.com", "USER_EMAIL_ALREADY_IN_USE"),
        ("bloqueado@exemplo.com", "USER_EMAIL_ALREADY_IN_USE"),
        ("convidado@exemplo.com", "USER_INVITATION_ALREADY_PENDING"),
        ("expirado@exemplo.com", "USER_INVITATION_ALREADY_PENDING"),
        ("inativo@exemplo.com", "USER_EMAIL_BELONGS_TO_INACTIVE_USER"),
    ],
)
def test_email_em_uso_retorna_409_com_o_codigo_do_caso(api: Api, email: str, code: str) -> None:
    response = api.invite(_body(email))

    assert response.status_code == 409
    assert _error(response)["code"] == code
    assert api.structure.calls == []


# Criterio 19 -------------------------------------------------------------------------


def test_novo_convite_para_convite_cancelado_reaproveita_o_registro(api: Api) -> None:
    response = api.invite(_body("cancelado@exemplo.com", admissionDate="2026-09-01"))

    assert response.status_code == 201
    assert response.json()["data"]["id"] == "user-canc"
    user = api.user("cancelado@exemplo.com")
    assert (user.status, user.admission_date) == ("invited", date(2026, 9, 1))


# Criterio 13 -------------------------------------------------------------------------


def test_falha_no_envio_retorna_503_e_a_repeticao_retoma_sem_duplicar(api: Api) -> None:
    # Sem a confirmacao da Auth API, que envia o e-mail unico do convite (TASK-USER-020).
    api.issuer.failing = True

    first = api.invite()

    assert first.status_code == 503
    assert _error(first)["code"] == "SERVICE_UNAVAILABLE"

    api.issuer.failing = False
    again = api.invite()

    assert again.status_code == 201
    assert api.count(UserModel) == 9  # 8 da carga + 1 convidado, sem duplicar
    # A emissao repetida usa a mesma chave: a Auth API nao gera duas senhas validas.
    keys = {key for _, key in api.issuer.calls}
    assert len(keys) == 1
    with api.factory() as session:
        sends = list(session.scalars(select(InvitationSendModel)))
    assert len(sends) == 1 and sends[0].completed_at is not None


def test_envio_pendente_de_outro_autor_e_convite_pendente(api: Api) -> None:
    api.issuer.failing = True
    api.invite()
    with api.factory.begin() as session:
        send = session.scalar(select(InvitationSendModel))
        send.requested_by = "outro-gestor"
    api.issuer.failing = False

    response = api.invite()

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVITATION_ALREADY_PENDING"


def test_convite_ja_enviado_nao_e_retomado(api: Api) -> None:
    api.invite()

    response = api.invite()

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVITATION_ALREADY_PENDING"
    assert len(api.issuer.calls) == 1


# Criterio 14 -------------------------------------------------------------------------


def test_estrutura_indisponivel_retorna_503_sem_registrar(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.invite()

    assert response.status_code == 503
    assert api.user("nova@exemplo.com") is None
    assert api.issuer.calls == []


# Criterio 22 (envio) -----------------------------------------------------------------


def test_envio_gera_auditoria_com_os_campos_do_adr_008_sem_segredo(api: Api) -> None:
    api.invite()

    invited, sent = api.audit.events
    assert invited.action is AuditAction.USER_INVITED
    assert sent.action is AuditAction.INVITATION_SENT
    for event in (invited, sent):
        assert (event.user_id, event.correlation_id, event.success) == ("user-admin", "corr-1", True)
        assert event.resource_type == "user"
    assert "password" not in str(sent.metadata).lower()


def test_falha_no_envio_e_auditada(api: Api) -> None:
    api.issuer.failing = True

    api.invite()

    sent = api.audit.events[-1]
    assert (sent.action, sent.success) == (AuditAction.INVITATION_SENT, False)
    assert sent.metadata["failure"] == "TemporaryPasswordUnavailableError"


def test_repasse_do_token_e_da_correlacao_a_estrutura(api: Api) -> None:
    api.invite()

    assert api.structure.calls == [
        ("property-1", "sector-reception", "jt-recep", "pode-convidar", "corr-1")
    ]
