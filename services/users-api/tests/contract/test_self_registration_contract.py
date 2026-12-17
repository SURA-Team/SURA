"""`getMyProfile` e `completeMyRegistration` do contrato de Usuarios (TASK-USER-021).

Banco SQLite em memoria com os repositorios reais; Estrutura Organizacional, a Auth API,
o Servico de Arquivos e a auditoria sao dubles.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from openapi_support import assert_matches
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_chat_member_sync,
    get_official_link_repository,
    get_permission_resolver,
    get_structure_directory,
    get_user_directory,
)
from users_api.api.self_registration import (
    get_files_api_links_client,
    get_files_api_photo_status_client,
    get_self_profile_repository,
)
from users_api.application.errors import InvalidFieldError, ProfilePhotoUnavailableError
from users_api.application.ports.invitation import StructureReadDeniedError
from users_api.application.ports.permission_resolver import PasswordChangeRequiredError
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames, NamedRef
from users_api.domain.permissions import Principal
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_self_profile_repository import (
    PostgresSelfProfileRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.main import app

SENT_AT = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
LINK = ("property-1", "sector-1", "jt-1")
NAMES = {"property-1": "Sede Curitiba", "sector-1": "Recepção", "jt-1": "Recepcionista"}

# (id, situacao, CPF ja gravado)
USERS = [
    ("convidado", "invited", None),
    ("pendente", "registration_pending", None),
    ("ativo", "active", "52998224725"),
    ("inativo", "inactive", None),
]

VALID = {
    "firstName": "Adriana",
    "lastName": "Almeida",
    "cpf": "11144477735",
    "phone": "+5541999998888",
    "address": {
        "postalCode": "80010000",
        "street": "Rua XV de Novembro",
        "district": "Centro",
        "city": "Curitiba",
        "state": "PR",
    },
}


class FakeResolver:
    """O token e o proprio id do usuario; `restrito` simula a sessao do primeiro acesso."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        if access_token == "restrito":
            raise PasswordChangeRequiredError
        return Principal((), user_id=None if access_token == "sem-sub" else access_token)


@dataclass
class FakeStructure:
    error: Exception | None = None
    calls: list[str] = field(default_factory=list)

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        self.calls.append(f"names:{access_token}")
        if self.error is not None:
            raise self.error
        return LinkNames(
            properties={p: NAMES[p] for p in property_ids},
            sectors={s: NAMES[s] for s in sector_ids},
            job_titles={j: NAMES[j] for j in job_title_ids},
            managers={"property-1": NamedRef("user-20", "Bruno Costa")},
        )


@dataclass
class FakeLinks:
    error: Exception | None = None
    calls: list[tuple[str, str, str]] = field(default_factory=list)

    def for_request(self, access_token: str, correlation_id: str | None) -> FakeLinks:
        del correlation_id
        self.token = access_token
        return self

    def link(self, file_id: str, user_id: str) -> None:
        self.calls.append((file_id, user_id, self.token))
        if self.error is not None:
            raise self.error


@dataclass
class FakePhotoStatuses:
    """Situacao da foto de mentira, por `photoFileId` (SPEC-017, `issueFileReadUrl`)."""

    by_file: dict[str, str | None] = field(default_factory=dict)
    calls: list[tuple[str, str]] = field(default_factory=list)

    def for_request(self, access_token: str, correlation_id: str | None) -> FakePhotoStatuses:
        del correlation_id
        self.token = access_token
        return self

    def status(self, file_id: str) -> str | None:
        self.calls.append((file_id, self.token))
        return self.by_file.get(file_id, "verifying")


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: FakeStructure
    links: FakeLinks
    audit: InMemoryAuditTrail
    photo_statuses: FakePhotoStatuses

    def me(self, token: str, query: str = ""):
        return self.client.get(
            f"/api/v1/users/me{query}", headers={"Authorization": f"Bearer {token}"}
        )

    def register(self, token: str, body: dict):
        return self.client.post(
            "/api/v1/users/me/registration",
            json=body,
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def user(self, user_id: str) -> UserModel:
        with self.factory() as session:
            return session.get(UserModel, user_id)

    def actions(self) -> list[AuditAction]:
        return [event.action for event in self.audit.events]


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
        for user_id, status, cpf in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    cpf=cpf,
                    invitation_sent_at=SENT_AT,
                )
            )
        session.flush()
        for user_id, _, _ in USERS:
            session.add(UserOfficialLinkModel(user_id=user_id, property_id=LINK[0], sector_id=LINK[1], job_title_id=LINK[2]))

    structure, links, audit = FakeStructure(), FakeLinks(), InMemoryAuditTrail()
    photo_statuses = FakePhotoStatuses()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_self_profile_repository] = lambda: PostgresSelfProfileRepository(factory)
    app.dependency_overrides[get_user_directory] = lambda: PostgresUserDirectory(factory)
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_structure_directory] = lambda: structure
    app.dependency_overrides[get_files_api_links_client] = lambda: links
    app.dependency_overrides[get_files_api_photo_status_client] = lambda: photo_statuses
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_chat_member_sync] = FakeChatMembers

    try:
        yield Api(TestClient(app), factory, structure, links, audit, photo_statuses)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


def _with(**changes) -> dict:
    return {**VALID, **changes}


def _with_address(**changes) -> dict:
    return {**VALID, "address": {**VALID["address"], **changes}}


# getMyProfile ------------------------------------------------------------------------


def test_primeira_consulta_do_convidado_passa_a_cadastro_pendente(api: Api) -> None:
    response = api.me("convidado")

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "registration_pending"
    assert api.user("convidado").status == "registration_pending"
    assert api.actions() == [AuditAction.USER_REGISTRATION_STARTED]


def test_consulta_repetida_nao_registra_a_passagem_de_novo(api: Api) -> None:
    api.me("convidado")
    api.me("convidado")

    assert api.actions() == [AuditAction.USER_REGISTRATION_STARTED]


def test_sessao_restrita_nao_passa_o_convidado_a_cadastro_pendente(api: Api) -> None:
    response = api.me("restrito")

    assert response.status_code == 403
    assert _error(response)["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"
    assert api.user("convidado").status == "invited"


def test_perfil_do_ativo_traz_os_dados_pessoais_e_nao_muda_a_situacao(api: Api) -> None:
    response = api.me("ativo")

    data = response.json()["data"]
    assert response.status_code == 200
    assert data["status"] == "active"
    assert data["cpf"] == "52998224725"
    assert data["officialLink"]["property"] == {"id": "property-1", "name": "Sede Curitiba"}
    assert data["manager"] == {"id": "user-20", "name": "Bruno Costa"}
    assert api.structure.calls == ["names:ativo"]
    assert api.actions() == []


def test_perfil_sem_personal_data_read_traz_o_proprio_email_completo(api: Api) -> None:
    # ADR-055, item 1: o resolvedor nao da nenhuma permissao, e a pessoa ve os proprios dados.
    with api.factory.begin() as session:
        session.get(UserModel, "ativo").phone = "41999998888"

    body = api.me("ativo").json()

    assert_matches(body, "UserEnvelope")
    assert body["data"]["email"] == "ativo@exemplo.com"
    assert body["data"]["cpf"] == "52998224725"
    assert body["data"]["phone"] == "41999998888"
    assert not {"maskedCpf", "maskedEmail", "maskedPhone"} & set(body["data"])


def test_estrutura_recusando_a_leitura_devolve_o_perfil_sem_vinculo(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("structures.properties.read")

    response = api.me("convidado")

    data = response.json()["data"]
    assert response.status_code == 200
    assert data["status"] == "registration_pending"
    assert "officialLink" not in data
    assert "manager" not in data


def test_perfil_sem_token_responde_401(api: Api) -> None:
    response = api.client.get("/api/v1/users/me")

    assert response.status_code == 401


def test_token_sem_usuario_responde_401(api: Api) -> None:
    assert api.me("sem-sub").status_code == 401


def test_token_de_usuario_inexistente_responde_401(api: Api) -> None:
    assert api.me("fantasma").status_code == 401


def test_perfil_com_parametro_de_consulta_responde_400(api: Api) -> None:
    response = api.me("ativo", "?x=1")

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"


# completeMyRegistration --------------------------------------------------------------


def test_autocadastro_valido_sem_foto_leva_a_ativo(api: Api) -> None:
    api.me("convidado")

    response = api.register("convidado", VALID)

    data = response.json()["data"]
    assert response.status_code == 200
    assert data["status"] == "active"
    assert data["name"] == "Adriana Almeida"
    assert data["cpf"] == "11144477735"
    # Enviado com +55, gravado so com os digitos (SPEC-021, historia 2, cenario 3).
    assert data["phone"] == "41999998888"
    assert data["address"] == VALID["address"]
    assert "photoFileId" not in data
    user = api.user("convidado")
    assert user.status == "active"
    assert user.registered_at is not None
    assert api.links.calls == []


def test_autocadastro_registra_auditoria_sem_dados_pessoais(api: Api) -> None:
    api.register("pendente", VALID)

    [event] = [e for e in api.audit.events if e.action == AuditAction.USER_REGISTRATION_COMPLETED]
    assert event.user_id == "pendente"
    assert event.resource_id == "pendente"
    assert event.correlation_id == "corr-1"
    assert event.metadata == {"withPhoto": False}
    assert "11144477735" not in repr(event)


def test_autocadastro_direto_do_convidado_tambem_e_aceito(api: Api) -> None:
    response = api.register("convidado", VALID)

    assert response.status_code == 200
    assert api.actions() == [
        AuditAction.USER_REGISTRATION_STARTED,
        AuditAction.USER_REGISTRATION_COMPLETED,
    ]


def test_numero_e_complemento_podem_faltar_ou_vir_preenchidos(api: Api) -> None:
    response = api.register("pendente", _with_address(number="100", complement="Sala 3"))

    assert response.status_code == 200
    assert response.json()["data"]["address"]["number"] == "100"
    assert response.json()["data"]["address"]["complement"] == "Sala 3"


def test_endereco_preenchido_manualmente_e_aceito(api: Api) -> None:
    # Sem consulta ao ViaCEP: o servico so confere o formato (ADR-027).
    body = _with_address(postalCode="99999999", street="Rua Manual", district="Bairro", city="Cidade", state="SC")

    assert api.register("pendente", body).status_code == 200


def test_foto_e_vinculada_ao_perfil_com_o_token_do_usuario(api: Api) -> None:
    response = api.register("pendente", _with(photoFileId="file-1"))

    assert response.status_code == 200
    assert response.json()["data"]["photoFileId"] == "file-1"
    assert api.links.calls == [("file-1", "pendente", "pendente")]


def test_foto_inexistente_responde_400_e_nada_e_gravado(api: Api) -> None:
    api.links.error = InvalidFieldError("photoFileId")

    response = api.register("pendente", _with(photoFileId="file-x"))

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "photoFileId"}
    user = api.user("pendente")
    assert user.status == "registration_pending"
    assert user.cpf is None


def test_arquivos_indisponivel_responde_503_e_nada_e_gravado(api: Api) -> None:
    api.links.error = ProfilePhotoUnavailableError()

    response = api.register("pendente", _with(photoFileId="file-1"))

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.user("pendente").status == "registration_pending"


@pytest.mark.parametrize("cpf", ["11144477736", "11111111111", "1114447773", "111.444.777-35"])
def test_cpf_invalido_responde_400(api: Api, cpf: str) -> None:
    response = api.register("pendente", _with(cpf=cpf))

    assert response.status_code == 400
    assert _error(response) == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "cpf", "fields": ["cpf"]},
    }


def test_cpf_de_outro_usuario_responde_409(api: Api) -> None:
    response = api.register("pendente", _with(cpf="52998224725"))

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_CPF_ALREADY_IN_USE"
    assert _error(response)["message"] == "Este CPF já está cadastrado."
    assert api.user("pendente").status == "registration_pending"


def test_cpf_de_outro_usuario_nao_revela_o_dono_nem_a_situacao(api: Api) -> None:
    """SPEC-017, FR-003 (T048): o 409 traz `details` vazio, sem dado de quem tem o CPF."""

    response = api.register("pendente", _with(cpf="52998224725"))

    error = _error(response)
    assert not error.get("details")
    assert "ativo" not in response.text
    assert "52998224725" not in response.text


def test_varios_campos_invalidos_trazem_todos_em_fields_na_ordem_do_corpo(api: Api) -> None:
    """SPEC-017, FR-002 e D3 (T021): `details.field` e o primeiro, e `details.fields`
    traz todos, sem repeticao, na ordem do corpo, sem ecoar os valores."""

    body = _with(firstName="  ", phone="41899998888", cpf="11144477736")
    body["address"] = {**VALID["address"], "postalCode": "8001A000", "city": ""}

    response = api.register("pendente", body)

    assert response.status_code == 400
    details = _error(response)["details"]
    assert details["field"] == "firstName"
    assert "reason" not in details
    assert details["fields"] == [
        "firstName",
        "cpf",
        "phone",
        "address.postalCode",
        "address.city",
    ]
    for value in ("41899998888", "11144477736", "8001A000"):
        assert value not in response.text
    assert api.user("pendente").status == "registration_pending"


def test_motivo_acompanha_o_primeiro_campo_da_lista(api: Api) -> None:
    """`details.reason` se refere a `details.field` (SPEC-021 com a SPEC-017)."""

    body = _with(phone="(20) 99999-8888")
    body["address"] = {**VALID["address"], "postalCode": "8001000"}

    response = api.register("pendente", body)

    details = _error(response)["details"]
    assert details == {
        "field": "phone",
        "reason": "invalid_area_code",
        "fields": ["phone", "address.postalCode"],
    }


@pytest.mark.parametrize(
    "body, field_name",
    [
        ({k: v for k, v in VALID.items() if k != "firstName"}, "firstName"),
        (_with(lastName="   "), "lastName"),
        ({k: v for k, v in VALID.items() if k != "phone"}, "phone"),
        ({k: v for k, v in VALID.items() if k != "address"}, "address"),
        (_with_address(state="pr"), "address.state"),
        (_with_address(city=""), "address.city"),
        (_with(email="x@exemplo.com"), "email"),
    ],
)
def test_campo_ausente_invalido_ou_desconhecido_responde_400(
    api: Api, body: dict, field_name: str
) -> None:
    response = api.register("pendente", body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field_name, "fields": [field_name]}


@pytest.mark.parametrize("postal_code", ["8001A000", "8001000", "800100000"])
def test_cep_fora_do_formato_responde_400_com_o_motivo(api: Api, postal_code: str) -> None:
    """SPEC-021, historia 3, cenario 3."""

    response = api.register("pendente", _with_address(postalCode=postal_code))

    assert response.status_code == 400
    assert _error(response)["details"] == {
        "field": "address.postalCode",
        "reason": "invalid_format",
        "fields": ["address.postalCode"],
    }
    assert postal_code not in response.text


def test_cep_com_mascara_e_gravado_com_os_8_digitos(api: Api) -> None:
    """SPEC-021, historia 3, cenario 4."""

    response = api.register("pendente", _with_address(postalCode="80010-000"))

    assert response.status_code == 200, response.text
    assert response.json()["data"]["address"]["postalCode"] == "80010000"


@pytest.mark.parametrize(
    ("phone", "reason"),
    [
        ("41899998888", "invalid_format"),
        ("+1 415 555 0100", "invalid_format"),
        ("(20) 99999-8888", "invalid_area_code"),
    ],
)
def test_telefone_invalido_responde_400_com_o_motivo_e_sem_o_valor(
    api: Api, phone: str, reason: str
) -> None:
    """SPEC-021, historia 2, cenario 2."""

    response = api.register("pendente", _with(phone=phone))

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": "phone", "reason": reason, "fields": ["phone"]}
    assert phone not in response.text
    assert api.user("pendente").status == "registration_pending"


@pytest.mark.parametrize("user_id", ["ativo", "inativo"])
def test_fora_de_cadastro_pendente_responde_409(api: Api, user_id: str) -> None:
    response = api.register(user_id, _with(cpf="11144477735"))

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"


def test_autocadastro_repetido_responde_409(api: Api) -> None:
    api.register("pendente", VALID)

    assert api.register("pendente", VALID).status_code == 409


def test_autocadastro_sem_token_responde_401(api: Api) -> None:
    assert api.client.post("/api/v1/users/me/registration", json=VALID).status_code == 401


def test_me_nao_e_lido_como_identificador_de_getuser(api: Api) -> None:
    # Sem `users.users.read`, `getUser` responderia 403; `getMyProfile` so exige o token.
    assert api.me("ativo").status_code == 200


@pytest.mark.parametrize(
    "body, value",
    [
        (_with(phone="(20) 99999-8888"), "(20) 99999-8888"),
        (_with_address(postalCode="8001A-000"), "8001A-000"),
    ],
)
def test_recusa_de_telefone_e_cep_nao_grava_o_valor_em_nenhum_log(
    api: Api, caplog: pytest.LogCaptureFixture, body: dict, value: str
) -> None:
    """SPEC-021, SC-004 e principio IV: o valor recusado nao vai para o log."""

    caplog.set_level(logging.DEBUG)

    response = api.register("pendente", body)

    assert response.status_code == 400
    assert value not in caplog.text
    assert all(value not in repr(record.__dict__) for record in caplog.records)


# --- `photoStatus` nas respostas do proprio perfil (SPEC-017, US6, T061) -------------


@pytest.mark.parametrize("photo_status", ["approved", "verifying", "rejected"])
def test_perfil_com_foto_traz_photo_status(api: Api, photo_status: str) -> None:
    api.photo_statuses.by_file["file-1"] = photo_status
    api.register("pendente", _with(photoFileId="file-1"))

    response = api.me("pendente")

    assert response.status_code == 200
    assert response.json()["data"]["photoStatus"] == photo_status
    # A consulta leva o token do proprio usuario (`X-Forwarded-Authorization`).
    assert api.photo_statuses.calls[-1] == ("file-1", "pendente")


def test_autocadastro_com_foto_devolve_photo_status(api: Api) -> None:
    response = api.register("pendente", _with(photoFileId="file-1"))

    assert response.json()["data"]["photoStatus"] == "verifying"


def test_perfil_sem_foto_omite_photo_status_sem_consultar_arquivos(api: Api) -> None:
    api.register("pendente", _with())

    data = api.me("pendente").json()["data"]

    assert "photoStatus" not in data
    assert api.photo_statuses.calls == []


def test_arquivos_indisponivel_omite_photo_status_e_responde_200(api: Api) -> None:
    api.register("pendente", _with(photoFileId="file-1"))
    api.photo_statuses.by_file["file-1"] = None

    response = api.me("pendente")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["photoFileId"] == "file-1"
    assert "photoStatus" not in data

