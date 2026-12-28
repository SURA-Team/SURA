"""Gestao dos convites do contrato de Usuarios (TASK-USER-005, parte 2).

`listInvitations`, `resendInvitation`, `cancelInvitation`, expiracao ao consultar e
historico. Os fakes de Estrutura e da Auth API sao os da parte 1.
"""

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
from test_invitation_contract import FakeIssuer, FakeResolver, FakeStructure

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_official_link_repository,
    get_permission_resolver,
    get_structure_directory,
    get_temporary_password_issuer,
    get_temporary_password_revoker,
)
from users_api.application.errors import TemporaryPasswordRevocationUnavailableError
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames
from users_api.domain.permissions import (
    INVITATIONS_CREATE,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    InvitationCancellationModel,
    InvitationEventModel,
    InvitationSendModel,
    JobTitleRoleModel,
    RoleModel,
    UserModel,
    UserOfficialLinkModel,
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

INVITE_PATH = LIST_PATH = "/api/v1/users/invitations"
PAST = datetime(2020, 1, 1, 12, 0, tzinfo=UTC)
FUTURE = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)


SECTOR_NAMES = {"sector-reception": "Recepção", "sector-kitchen": "Cozinha"}


@dataclass
class Structure(FakeStructure):
    """Acrescenta os nomes do vinculo guardado (`names`)."""

    name_calls: list[tuple] = field(default_factory=list)

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        ids = (sorted(set(property_ids)), sorted(set(sector_ids)), sorted(set(job_title_ids)))
        self.name_calls.append((*ids, access_token, correlation_id))
        if self.error is not None:
            raise self.error
        return LinkNames(
            {item: "Sede Curitiba" for item in ids[0]},
            {item: SECTOR_NAMES[item] for item in ids[1]},
            {item: "Recepcionista" for item in ids[2]},
        )


@dataclass
class FakeRevoker:
    """`revokeTemporaryPassword`; guarda a situacao do usuario no momento da chamada."""

    factory: sessionmaker[Session]
    failing: bool = False
    calls: list[tuple[str, str, str]] = field(default_factory=list)

    def revoke(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        with self.factory() as session:
            status = session.get(UserModel, user_id).status
        self.calls.append((user_id, idempotency_key, status))
        if self.failing:
            raise TemporaryPasswordRevocationUnavailableError


class Resolver(FakeResolver):
    """Acrescenta `outro-convidador`, com a permissao sem escopo e outro usuario."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        if access_token == "outro-convidador":
            return Principal((GrantedPermission(INVITATIONS_CREATE),), user_id="user-outro")
        return super().resolve(access_token, correlation_id)


def _invited(
    user_id: str,
    status: str = "invited",
    *,
    inviter: str | None = "user-admin",
    sent_at: datetime | None = datetime(2026, 10, 20, 10, 0, tzinfo=UTC),
    expires_at: datetime | None = FUTURE,
    sector: str = "sector-reception",
) -> list:
    """Convidado com vinculo e, quando `sent_at` existe, o envio concluido."""

    rows: list = [
        UserModel(
            id=user_id,
            email=f"{user_id}@exemplo.com",
            status=status,
            created_at=datetime(2026, 10, 19, 9, 0, tzinfo=UTC),
            admission_date=date(2026, 10, 5),
            invited_by=inviter,
            invitation_sent_at=sent_at,
            invitation_expires_at=expires_at,
        ),
        UserOfficialLinkModel(
            user_id=user_id, property_id="property-1", sector_id=sector, job_title_id="jt-recep"
        ),
    ]
    rows.append(
        InvitationSendModel(
            id=f"send-{user_id}",
            user_id=user_id,
            requested_by=inviter,
            requested_at=datetime(2026, 10, 20, 9, 59, tzinfo=UTC),
            completed_at=sent_at,
            expires_at=expires_at if sent_at else None,
        )
    )
    return rows


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: Structure
    issuer: FakeIssuer
    audit: InMemoryAuditTrail
    revoker: FakeRevoker

    def call(self, method: str, path: str, token: str = "pode-convidar", **kwargs):
        headers = {"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"}
        return self.client.request(method, path, headers=headers, **kwargs)

    def invite(self, email: str = "nova@exemplo.com", token: str = "pode-convidar"):
        body = {
            "email": email,
            "officialLink": {
                "propertyId": "property-1",
                "sectorId": "sector-reception",
                "jobTitleId": "jt-recep",
            },
            "admissionDate": "2026-10-05",
        }
        return self.call("POST", INVITE_PATH, token, json=body)

    def status(self, user_id: str) -> str:
        with self.factory() as session:
            return session.get(UserModel, user_id).status

    def events(self, user_id: str) -> list[InvitationEventModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(InvitationEventModel)
                    .where(InvitationEventModel.user_id == user_id)
                    .order_by(InvitationEventModel.occurred_at)
                )
            )

    def audited(self, action: AuditAction) -> list:
        return [event for event in self.audit.events if event.action is action]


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
                UserModel(id="user-outro", email="outro@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add(JobTitleRoleModel(job_title_id="jt-recep", role_code="recepcao"))
        session.add_all(
            _invited("conv-1")
            + _invited(
                "conv-2",
                "invitation_expired",
                sent_at=datetime(2026, 10, 18, 10, 0, tzinfo=UTC),
                expires_at=datetime(2026, 10, 19, 10, 0, tzinfo=UTC),
                sector="sector-kitchen",
            )
            + _invited("conv-velho", sent_at=datetime(2019, 12, 31, 12, 0, tzinfo=UTC), expires_at=PAST)
            + _invited("conv-outro", inviter="user-outro")
            + _invited("conv-pendente", sent_at=None, expires_at=None)
            + _invited("conv-canc", "invitation_cancelled")
            + _invited("ativo-convidado", "active")
            + _invited("pend-convidado", "registration_pending")
        )

    structure, issuer, audit = Structure(), FakeIssuer(), InMemoryAuditTrail()
    revoker = FakeRevoker(factory)
    app.dependency_overrides[get_permission_resolver] = lambda: Resolver()
    app.dependency_overrides[get_temporary_password_revoker] = lambda: revoker
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(factory)
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_structure_directory] = lambda: structure
    app.dependency_overrides[get_temporary_password_issuer] = lambda: issuer
    app.dependency_overrides[get_audit_trail] = lambda: audit

    try:
        yield Api(TestClient(app), factory, structure, issuer, audit, revoker)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


def _ids(response) -> list[str]:
    return [item["id"] for item in response.json()["data"]["items"]]


# Criterio 15 -------------------------------------------------------------------------


def test_lista_inclui_so_os_convites_do_solicitante_convidados_e_expirados(api: Api) -> None:
    response = api.call("GET", LIST_PATH)

    assert response.status_code == 200
    # Do mais recente para o mais antigo. Fora: outro autor, envio nunca concluido,
    # cancelado, ativo e cadastro pendente.
    assert _ids(response) == ["conv-1", "conv-2", "conv-velho"]
    assert response.json()["data"]["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 3,
        "totalPages": 1,
    }


def test_outro_autor_ve_so_os_proprios_convites(api: Api) -> None:
    assert _ids(api.call("GET", LIST_PATH, token="outro-convidador")) == ["conv-outro"]


def test_item_da_lista_e_o_user_do_contrato(api: Api) -> None:
    [first, second, _] = api.call("GET", LIST_PATH).json()["data"]["items"]

    assert first == {
        "id": "conv-1",
        "email": "conv-1@exemplo.com",
        "status": "invited",
        "officialLink": {
            "property": {"id": "property-1", "name": "Sede Curitiba"},
            "sector": {"id": "sector-reception", "name": "Recepção"},
            "jobTitle": {"id": "jt-recep", "name": "Recepcionista"},
        },
        "admissionDate": "2026-10-05",
        "invitation": {
            "invitedBy": {"id": "user-admin", "name": "Ana Prado"},
            "sentAt": "2026-10-20T10:00:00Z",
            "expiresAt": "2030-01-01T12:00:00Z",
        },
        "documentFileIds": [],
        "createdAt": "2026-10-19T09:00:00Z",
    }
    assert (second["status"], second["officialLink"]["sector"]["name"]) == ("invitation_expired", "Cozinha")


def test_lista_reenvio_e_cancelamento_sem_personal_data_read_devolvem_o_email_completo(
    api: Api,
) -> None:
    # ADR-055, item 6: quem convidou continua vendo o e-mail que ele mesmo informou.
    [listed, *_] = api.call("GET", LIST_PATH).json()["data"]["items"]
    resent = api.call("POST", _resend("conv-1")).json()["data"]
    cancelled = api.call("POST", _cancel("conv-1")).json()["data"]

    for data in (listed, resent, cancelled):
        assert_matches(data, "UserWithEmail")
        assert data["email"] == "conv-1@exemplo.com"
        assert "maskedEmail" not in data


def test_filtro_por_situacao(api: Api) -> None:
    response = api.call("GET", LIST_PATH, params={"status": "invitation_expired"})

    # `conv-velho` venceu e foi detectado antes da consulta.
    assert _ids(response) == ["conv-2", "conv-velho"]


def test_pagina_alem_da_ultima_devolve_a_ultima(api: Api) -> None:
    response = api.call("GET", LIST_PATH, params={"page": 9, "pageSize": 2})

    assert _ids(response) == ["conv-velho"]
    assert response.json()["data"]["pagination"] == {
        "page": 2,
        "pageSize": 2,
        "totalItems": 3,
        "totalPages": 2,
    }


@pytest.mark.parametrize(
    ("params", "field_name"),
    [
        ({"pageSize": 101}, "pageSize"),
        ({"page": 0}, "page"),
        ({"status": "invitation_cancelled"}, "status"),
        ({"email": "x"}, "email"),
    ],
    ids=["pageSize-acima-de-100", "page-zero", "situacao-fora-do-filtro", "parametro-desconhecido"],
)
def test_parametro_invalido_retorna_400(api: Api, params: dict, field_name: str) -> None:
    response = api.call("GET", LIST_PATH, params=params)

    assert response.status_code == 400
    assert _error(response) == _error(response) | {"code": "VALIDATION_ERROR", "details": {"field": field_name}}


def test_nomes_sao_buscados_uma_vez_por_id_distinto_com_o_token(api: Api) -> None:
    api.call("GET", LIST_PATH)

    assert api.structure.name_calls == [
        (["property-1"], ["sector-kitchen", "sector-reception"], ["jt-recep"], "pode-convidar", "corr-1")
    ]


def test_lista_vazia_nao_consulta_estrutura(api: Api) -> None:
    response = api.call(
        "GET", LIST_PATH, params={"status": "invitation_expired"}, token="outro-convidador"
    )

    assert response.status_code == 200
    assert response.json()["data"] == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
    }
    assert api.structure.name_calls == []


def test_estrutura_indisponivel_na_lista_retorna_503(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.call("GET", LIST_PATH)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


def test_estrutura_recusa_quem_lista_retorna_403(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("structures.jobTitles.read")

    response = api.call("GET", LIST_PATH)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "structures.jobTitles.read"}


@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_lista_sem_permissao_irrestrita_retorna_403(api: Api, token: str) -> None:
    response = api.call("GET", LIST_PATH, token=token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.invitations.create"}


def _resend(user_id: str) -> str:
    return f"/api/v1/users/{user_id}/invitation/resend"


# Criterio 16 -------------------------------------------------------------------------


@pytest.mark.parametrize("user_id", ["conv-1", "conv-2"], ids=["convidado", "convite-expirado"])
def test_reenvio_invalida_a_senha_anterior_reenvia_os_emails_e_volta_a_convidado(
    api: Api, user_id: str
) -> None:
    response = api.call("POST", _resend(user_id))

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["id"], data["status"]) == (user_id, "invited")
    assert data["invitation"]["expiresAt"] == "2030-01-02T13:00:00Z"
    assert data["officialLink"]["property"] == {"id": "property-1", "name": "Sede Curitiba"}
    assert api.status(user_id) == "invited"
    # Outra `Idempotency-Key`: a Auth API invalida a senha anterior e envia de novo o
    # e-mail unico do convite; o Servico de Usuarios nao envia e-mail (TASK-USER-020).
    [(issued_for, key)] = api.issuer.calls
    assert issued_for == user_id and key != f"send-{user_id}"
    with api.factory() as session:
        user = session.get(UserModel, user_id)
        assert user.invitation_expires_at.replace(tzinfo=UTC) == datetime(2030, 1, 2, 13, 0, tzinfo=UTC)


def test_reenvio_nao_envia_e_mail_pelo_servico_de_usuarios(
    api: Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    # TASK-USER-020: so a Auth API envia o e-mail unico do convite (ADR-026).
    def no_smtp(*args, **kwargs):
        raise AssertionError("o Servico de Usuarios nao envia e-mail no reenvio")

    monkeypatch.setattr(smtplib, "SMTP", no_smtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", no_smtp)

    assert api.call("POST", _resend("conv-2")).status_code == 200


def test_reenvio_volta_a_convidado_antes_de_chamar_a_auth_api(api: Api) -> None:
    seen: list[str] = []
    issue = api.issuer.issue

    def issue_and_look(user_id: str, key: str, correlation_id: str | None) -> datetime:
        seen.append(api.status(user_id))
        return issue(user_id, key, correlation_id)

    api.issuer.issue = issue_and_look

    api.call("POST", _resend("conv-2"))

    assert seen == ["invited"]


def test_reenvio_que_falhou_retoma_com_a_mesma_chave(api: Api) -> None:
    api.issuer.failing = True

    first = api.call("POST", _resend("conv-2"))

    assert first.status_code == 503
    assert _error(first)["code"] == "SERVICE_UNAVAILABLE"

    api.issuer.failing = False
    again = api.call("POST", _resend("conv-2"))

    assert again.status_code == 200
    keys = [key for _, key in api.issuer.calls]
    assert len(keys) == 2 and len(set(keys)) == 1
    with api.factory() as session:
        sends = list(session.scalars(select(InvitationSendModel).where(InvitationSendModel.user_id == "conv-2")))
    assert len(sends) == 2 and all(send.completed_at is not None for send in sends)
    assert [event.type for event in api.events("conv-2")] == ["resent"]


def test_reenvio_com_estrutura_indisponivel_nao_muda_nada(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.call("POST", _resend("conv-2"))

    assert response.status_code == 503
    assert api.status("conv-2") == "invitation_expired"
    assert api.issuer.calls == []


# Criterio 18 (reenvio) ---------------------------------------------------------------


@pytest.mark.parametrize("user_id", ["pend-convidado", "ativo-convidado", "conv-canc"])
def test_reenvio_fora_das_situacoes_de_convite_retorna_409(api: Api, user_id: str) -> None:
    response = api.call("POST", _resend(user_id))

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"
    assert api.issuer.calls == []


# Criterio 20 (reenvio) ---------------------------------------------------------------


def test_reenvio_por_quem_nao_convidou_e_recusado(api: Api) -> None:
    response = api.call("POST", _resend("conv-1"), token="outro-convidador")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.invitations.create"}
    assert api.issuer.calls == []


def test_reenvio_de_usuario_inexistente_retorna_404(api: Api) -> None:
    response = api.call("POST", _resend("nao-existe"))

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_reenvio_sem_permissao_irrestrita_retorna_403(api: Api, token: str) -> None:
    assert api.call("POST", _resend("conv-1"), token=token).status_code == 403
    assert api.issuer.calls == []


def _cancel(user_id: str) -> str:
    return f"/api/v1/users/{user_id}/invitation/cancel"


# Criterio 17 -------------------------------------------------------------------------


@pytest.mark.parametrize("user_id", ["conv-1", "conv-2"], ids=["convidado", "convite-expirado"])
def test_cancelamento_revoga_a_senha_temporaria_e_passa_a_convite_cancelado(
    api: Api, user_id: str
) -> None:
    response = api.call("POST", _cancel(user_id))

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["id"], data["status"]) == (user_id, "invitation_cancelled")
    assert data["invitation"]["invitedBy"] == {"id": "user-admin", "name": "Ana Prado"}
    assert api.status(user_id) == "invitation_cancelled"
    # A situacao ja e `invitation_cancelled` quando a Auth API e chamada (RN-AUTH-01).
    [(revoked_for, key, status)] = api.revoker.calls
    assert (revoked_for, status) == (user_id, "invitation_cancelled") and key


def test_cancelamento_sem_confirmacao_retorna_503_e_a_repeticao_retoma(api: Api) -> None:
    api.revoker.failing = True

    first = api.call("POST", _cancel("conv-1"))

    assert first.status_code == 503
    assert _error(first)["code"] == "SERVICE_UNAVAILABLE"
    assert api.status("conv-1") == "invitation_cancelled"

    api.revoker.failing = False
    again = api.call("POST", _cancel("conv-1"))

    assert again.status_code == 200
    keys = [key for _, key, _ in api.revoker.calls]
    assert len(keys) == 2 and len(set(keys)) == 1
    # Depois de concluido, repetir e 409.
    done = api.call("POST", _cancel("conv-1"))
    assert (done.status_code, _error(done)["code"]) == (409, "USER_INVALID_STATE")
    assert len(api.revoker.calls) == 2


def test_novo_convite_com_o_cancelamento_pendente_retorna_409(api: Api) -> None:
    api.revoker.failing = True
    assert api.call("POST", _cancel("conv-1")).status_code == 503
    api.revoker.failing = False

    # Sem a revogacao confirmada, o novo convite espera a repeticao do cancelamento.
    refused = api.invite("conv-1@exemplo.com")
    assert (refused.status_code, _error(refused)["code"]) == (
        409,
        "USER_INVITATION_ALREADY_PENDING",
    )

    assert api.call("POST", _cancel("conv-1")).status_code == 200
    # Repetido e confirmado, o cancelamento entra no historico, e o e-mail aceita um novo
    # convite (criterio 19).
    assert [event.type for event in api.events("conv-1")] == ["cancelled"]
    assert api.invite("conv-1@exemplo.com").status_code == 201

    [(_, first, _), (_, again, _)] = api.revoker.calls
    assert first == again
    with api.factory() as session:
        [cancellation] = session.scalars(select(InvitationCancellationModel))
    assert cancellation.revoked_at is not None


def _age_pending_send(api: Api, user_id: str) -> None:
    """Envio pendente pedido ha mais de 24 h, como numa repeticao no dia seguinte."""

    with api.factory.begin() as session:
        pending = session.scalar(
            select(InvitationSendModel).where(
                InvitationSendModel.user_id == user_id,
                InvitationSendModel.completed_at.is_(None),
            )
        )
        pending.requested_at = datetime.now(UTC) - timedelta(hours=25)


def test_reenvio_repetido_depois_de_24_horas_usa_chave_nova(api: Api) -> None:
    api.issuer.failing = True
    assert api.call("POST", _resend("conv-2")).status_code == 503
    api.issuer.failing = False
    _age_pending_send(api, "conv-2")

    assert api.call("POST", _resend("conv-2")).status_code == 200

    # A mesma chave devolveria a emissao vencida: a repeticao emite com chave nova.
    [(_, stale), (_, fresh)] = api.issuer.calls
    assert stale != fresh
    with api.factory() as session:
        sends = list(
            session.scalars(select(InvitationSendModel).where(InvitationSendModel.user_id == "conv-2"))
        )
    assert {send.id for send in sends} == {"send-conv-2", fresh}
    assert all(send.completed_at is not None for send in sends)


def test_convite_inicial_repetido_depois_de_24_horas_usa_chave_nova(api: Api) -> None:
    api.issuer.failing = True
    first = api.invite("dia.seguinte@exemplo.com")
    assert first.status_code == 503
    api.issuer.failing = False
    with api.factory() as session:
        user_id = session.scalar(
            select(UserModel.id).where(UserModel.email == "dia.seguinte@exemplo.com")
        )
    _age_pending_send(api, user_id)

    assert api.invite("dia.seguinte@exemplo.com").status_code == 201

    [(_, stale), (_, fresh)] = api.issuer.calls
    assert stale != fresh


def test_cancelamento_descarta_o_reenvio_pendente(api: Api) -> None:
    api.issuer.failing = True
    assert api.call("POST", _resend("conv-2")).status_code == 503
    api.issuer.failing = False
    [(_, stale)] = api.issuer.calls

    assert api.call("POST", _cancel("conv-2")).status_code == 200
    assert api.invite("conv-2@exemplo.com").status_code == 201
    assert api.call("POST", _resend("conv-2")).status_code == 200

    # A chave do reenvio que falhou ja foi usada na Auth API: repeti-la devolveria a senha
    # revogada no cancelamento.
    keys = [key for _, key in api.issuer.calls]
    assert len(keys) == 3 and keys.count(stale) == 1
    with api.factory() as session:
        sends = list(session.scalars(select(InvitationSendModel).where(InvitationSendModel.user_id == "conv-2")))
    assert all(send.completed_at is not None for send in sends)


def test_novo_convite_depois_de_um_reenvio_que_falhou_retorna_409(api: Api) -> None:
    api.issuer.failing = True
    assert api.call("POST", _resend("conv-1")).status_code == 503
    api.issuer.failing = False

    response = api.invite("conv-1@exemplo.com")

    # O reenvio pendente nao e o envio inicial: o convite ja enviado continua como estava.
    assert (response.status_code, _error(response)["code"]) == (
        409,
        "USER_INVITATION_ALREADY_PENDING",
    )
    assert api.audited(AuditAction.USER_INVITED) == []
    assert len(api.issuer.calls) == 1


def test_novo_convite_para_e_mail_cancelado_descarta_as_datas_antigas(api: Api) -> None:
    api.issuer.failing = True
    assert api.invite("conv-canc@exemplo.com").status_code == 503

    with api.factory() as session:
        user = session.get(UserModel, "conv-canc")
        assert (user.status, user.invitation_sent_at, user.invitation_expires_at) == (
            "invited",
            None,
            None,
        )
    assert "conv-canc" not in _ids(api.call("GET", LIST_PATH))

    # A repeticao retoma o envio inicial que falhou, com a mesma chave.
    api.issuer.failing = False
    assert api.invite("conv-canc@exemplo.com").status_code == 201
    [(_, first), (_, again)] = api.issuer.calls
    assert first == again


def test_cancelamento_com_estrutura_indisponivel_nao_muda_nada(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.call("POST", _cancel("conv-1"))

    assert response.status_code == 503
    assert api.status("conv-1") == "invited"
    assert api.revoker.calls == []


# Criterio 18 (cancelamento) ----------------------------------------------------------


@pytest.mark.parametrize("user_id", ["pend-convidado", "ativo-convidado", "conv-canc"])
def test_cancelamento_fora_das_situacoes_de_convite_retorna_409(api: Api, user_id: str) -> None:
    response = api.call("POST", _cancel(user_id))

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"
    assert api.revoker.calls == []


# Criterio 20 (cancelamento) ----------------------------------------------------------


def test_cancelamento_por_quem_nao_convidou_e_recusado(api: Api) -> None:
    response = api.call("POST", _cancel("conv-1"), token="outro-convidador")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.invitations.create"}
    assert api.status("conv-1") == "invited"
    assert api.revoker.calls == []


def test_cancelamento_de_usuario_inexistente_retorna_404(api: Api) -> None:
    response = api.call("POST", _cancel("nao-existe"))

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_cancelamento_sem_permissao_irrestrita_retorna_403(api: Api, token: str) -> None:
    assert api.call("POST", _cancel("conv-1"), token=token).status_code == 403
    assert api.revoker.calls == []


# Criterio 21 -------------------------------------------------------------------------


def test_convite_vencido_passa_a_expirado_e_e_registrado_uma_unica_vez(api: Api) -> None:
    api.invite("primeira@exemplo.com")
    api.invite("segunda@exemplo.com")

    assert api.status("conv-velho") == "invitation_expired"
    assert [event.type for event in api.events("conv-velho")] == ["expired"]
    [audited] = api.audited(AuditAction.INVITATION_EXPIRED)
    assert (audited.resource_id, audited.user_id, audited.correlation_id) == ("conv-velho", None, "corr-1")
    # Os que ainda valem nao mudam.
    assert api.status("conv-1") == "invited"


def test_convite_vencido_com_envio_pendente_nao_expira(api: Api) -> None:
    with api.factory.begin() as session:
        session.get(UserModel, "conv-velho").invitation_sent_at = PAST
        session.add(
            InvitationSendModel(
                id="send-repeticao", user_id="conv-velho", requested_by="user-admin", requested_at=PAST
            )
        )

    api.invite()

    assert api.status("conv-velho") == "invited"
    assert api.audited(AuditAction.INVITATION_EXPIRED) == []


def test_pedido_sem_permissao_nao_detecta_a_expiracao(api: Api) -> None:
    assert api.invite(token="sem-permissao").status_code == 403

    assert api.status("conv-velho") == "invited"


# Criterio 22 (envio) -----------------------------------------------------------------


def test_envio_concluido_fica_no_historico_sem_a_senha(api: Api) -> None:
    user_id = api.invite().json()["data"]["id"]

    [event] = api.events(user_id)
    assert (event.type, event.actor_id) == ("sent", "user-admin")
    assert set(event.details) == {"sendId", "expiresAt"}


def test_reenvio_fica_no_historico_e_gera_auditoria_sem_a_senha(api: Api) -> None:
    api.call("POST", _resend("conv-velho"))

    # A expiracao e detectada antes do reenvio.
    assert [(event.type, event.actor_id) for event in api.events("conv-velho")] == [
        ("expired", None),
        ("resent", "user-admin"),
    ]
    [resent] = api.audited(AuditAction.INVITATION_RESENT)
    [sent] = api.audited(AuditAction.INVITATION_SENT)
    for event in (resent, sent):
        assert (event.resource_id, event.user_id, event.correlation_id) == ("conv-velho", "user-admin", "corr-1")
        assert "password" not in str(event.metadata).lower()


def test_cancelamento_fica_no_historico_e_gera_auditoria_sem_a_senha(api: Api) -> None:
    api.revoker.failing = True
    api.call("POST", _cancel("conv-1"))
    api.revoker.failing = False
    api.call("POST", _cancel("conv-1"))

    # Uma vez so, na confirmacao.
    assert [(event.type, event.actor_id) for event in api.events("conv-1")] == [("cancelled", "user-admin")]
    [cancelled] = api.audited(AuditAction.INVITATION_CANCELLED)
    failed, revoked = api.audited(AuditAction.TEMPORARY_PASSWORD_REVOKED)
    assert (failed.success, revoked.success) == (False, True)
    for event in (cancelled, failed, revoked):
        assert (event.resource_id, event.user_id, event.correlation_id) == ("conv-1", "user-admin", "corr-1")
        assert "password" not in str(event.metadata).lower()


def test_envio_que_falhou_nao_fica_no_historico(api: Api) -> None:
    api.issuer.failing = True

    api.invite()

    with api.factory() as session:
        user_id = session.scalar(select(UserModel.id).where(UserModel.email == "nova@exemplo.com"))
    assert api.events(user_id) == []
