"""`updateMyProfile` (`PATCH /users/me`) do contrato de Usuarios (TASK-USER-032).

Banco SQLite em memoria com os repositorios reais; Estrutura Organizacional e a auditoria
sao dubles, como em `test_self_registration_contract`.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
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

LINK = ("property-1", "sector-1", "jt-1")
NAMES = {"property-1": "Sede Curitiba", "sector-1": "Recepção", "jt-1": "Recepcionista"}


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        return Principal((), user_id=None if access_token == "sem-sub" else access_token)


@dataclass
class FakeStructure:
    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        del access_token, correlation_id
        return LinkNames(
            properties={p: NAMES[p] for p in property_ids},
            sectors={s: NAMES[s] for s in sector_ids},
            job_titles={j: NAMES[j] for j in job_title_ids},
            managers={"property-1": NamedRef("user-20", "Bruno Costa")},
        )


@dataclass
class FakeLinks:
    """`linkFile` de mentira (SPEC-017, D5)."""

    error: Exception | None = None
    calls: list[tuple[str, str]] = field(default_factory=list)

    def for_request(self, access_token: str, correlation_id: str | None) -> FakeLinks:
        del access_token, correlation_id
        return self

    def link(self, file_id: str, user_id: str) -> None:
        self.calls.append((file_id, user_id))
        if self.error is not None:
            raise self.error


@dataclass
class FakePhotoStatuses:
    """`issueFileReadUrl` de mentira: a situacao da foto por `photoFileId` (SPEC-017)."""

    by_file: dict[str, str | None] = field(default_factory=dict)

    def for_request(self, access_token: str, correlation_id: str | None) -> FakePhotoStatuses:
        del access_token, correlation_id
        return self

    def status(self, file_id: str) -> str | None:
        return self.by_file.get(file_id, "verifying")


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    audit: InMemoryAuditTrail
    links: FakeLinks
    photo_statuses: FakePhotoStatuses

    def patch(self, token: str, body: dict):
        return self.client.patch(
            "/api/v1/users/me",
            json=body,
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def user(self, user_id: str) -> UserModel:
        with self.factory() as session:
            return session.get(UserModel, user_id)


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
        session.add(
            UserModel(
                id="ativo",
                email="ativo@exemplo.com",
                status="active",
                first_name="Adriana",
                last_name="Almeida",
                cpf="52998224725",
                phone="+5541999990000",
                address_postal_code="80010000",
                address_street="Rua Antiga",
                address_district="Centro",
                address_city="Curitiba",
                address_state="PR",
            )
        )
        for user_id, status in [
            ("pendente", "registration_pending"),
            ("convidado", "invited"),
            ("inativo", "inactive"),
        ]:
            session.add(UserModel(id=user_id, email=f"{user_id}@exemplo.com", status=status))
        session.flush()
        session.add(
            UserOfficialLinkModel(
                user_id="ativo", property_id=LINK[0], sector_id=LINK[1], job_title_id=LINK[2]
            )
        )

    audit, links, photo_statuses = InMemoryAuditTrail(), FakeLinks(), FakePhotoStatuses()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_self_profile_repository] = lambda: (
        PostgresSelfProfileRepository(factory)
    )
    app.dependency_overrides[get_user_directory] = lambda: PostgresUserDirectory(factory)
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_structure_directory] = lambda: FakeStructure()
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_files_api_links_client] = lambda: links
    app.dependency_overrides[get_files_api_photo_status_client] = lambda: photo_statuses

    try:
        yield Api(TestClient(app), factory, audit, links, photo_statuses)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


def test_altera_so_o_campo_enviado_e_devolve_o_envelope(api: Api) -> None:
    response = api.patch("ativo", {"phone": "+5541988887777"})

    data = response.json()["data"]
    assert response.status_code == 200
    # Gravado so com os digitos, sem o +55 (SPEC-021, historia 2, cenario 5).
    assert data["phone"] == "41988887777"
    # O endereco nao enviado permanece.
    assert data["address"]["street"] == "Rua Antiga"
    assert data["officialLink"]["property"] == {"id": "property-1", "name": "Sede Curitiba"}
    assert data["manager"] == {"id": "user-20", "name": "Bruno Costa"}
    assert api.user("ativo").phone == "41988887777"


def test_altera_o_endereco(api: Api) -> None:
    novo = {
        "postalCode": "01001000",
        "street": "Praça da Sé",
        "district": "Sé",
        "city": "São Paulo",
        "state": "SP",
    }
    data = api.patch("ativo", {"address": novo}).json()["data"]

    assert data["address"] == novo
    assert api.user("ativo").phone == "+5541999990000"


def test_define_e_remove_a_data_de_nascimento(api: Api) -> None:
    definido = api.patch("ativo", {"birthDate": "1990-05-20"}).json()["data"]
    assert definido["birthDate"] == "1990-05-20"
    assert api.user("ativo").birth_date == date(1990, 5, 20)

    removido = api.patch("ativo", {"birthDate": None}).json()["data"]
    assert "birthDate" not in removido
    assert api.user("ativo").birth_date is None


def test_remove_a_foto_com_null(api: Api) -> None:
    api.patch("ativo", {"photoFileId": "file-1"})
    data = api.patch("ativo", {"photoFileId": None}).json()["data"]

    assert "photoFileId" not in data
    assert api.user("ativo").photo_file_id is None


def test_registration_pending_retorna_409(api: Api) -> None:
    response = api.patch("pendente", {"phone": "+5541988887777"})

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"


@pytest.mark.parametrize("user_id", ["convidado", "inativo"])
def test_fora_de_active_retorna_409(api: Api, user_id: str) -> None:
    assert api.patch(user_id, {"phone": "+5541988887777"}).status_code == 409


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"cpf": "11144477735"}, "cpf"),
        ({"email": "novo@exemplo.com"}, "email"),
        ({"firstName": "Outra"}, "firstName"),
        ({"admissionDate": "2026-10-05"}, "admissionDate"),
        ({"documentFileIds": ["file-1"]}, "documentFileIds"),
        ({"phone": None}, "phone"),
        ({"address": None}, "address"),
        ({"address": {"postalCode": "80010000"}}, "address.street"),
        ({"birthDate": "20/05/1990"}, "birthDate"),
    ],
)
def test_campo_desconhecido_ou_invalido_retorna_400(api: Api, body: dict, field: str) -> None:
    response = api.patch("ativo", body)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field}


# CEP (SPEC-021, historia 3, cenarios 3 e 4)

_ENDERECO = {
    "street": "Praça da Sé",
    "district": "Sé",
    "city": "São Paulo",
    "state": "SP",
}


def test_cep_fora_do_formato_retorna_400_com_o_motivo(api: Api) -> None:
    response = api.patch("ativo", {"address": {**_ENDERECO, "postalCode": "0100A-000"}})

    assert response.status_code == 400
    assert _error(response)["details"] == {
        "field": "address.postalCode",
        "reason": "invalid_format",
    }
    assert "0100A-000" not in response.text


def test_cep_com_mascara_e_gravado_com_os_8_digitos(api: Api) -> None:
    response = api.patch("ativo", {"address": {**_ENDERECO, "postalCode": "01001-000"}})

    assert response.status_code == 200, response.text
    assert response.json()["data"]["address"]["postalCode"] == "01001000"


# Telefone (SPEC-021, historia 2, cenario 5; FR-010)


@pytest.mark.parametrize(
    ("phone", "reason"),
    [
        ("  ", "invalid_format"),
        ("+5541888887777", "invalid_format"),
        ("5541999998888", "invalid_format"),
        ("(20) 99999-8888", "invalid_area_code"),
    ],
)
def test_telefone_invalido_retorna_400_com_o_motivo_e_sem_o_valor(
    api: Api, phone: str, reason: str
) -> None:
    response = api.patch("ativo", {"phone": phone})

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "phone", "reason": reason}
    assert phone.strip() == "" or phone not in response.text
    assert api.user("ativo").phone == "+5541999990000"


def test_telefone_antigo_fora_da_regra_nao_e_validado_quando_nao_e_enviado(api: Api) -> None:
    response = api.patch("ativo", {"birthDate": "1990-05-20"})

    assert response.status_code == 200
    # Gravado antes da regra, com +55: devolvido como esta (FR-010).
    assert response.json()["data"]["phone"] == "+5541999990000"


def test_corpo_vazio_retorna_400(api: Api) -> None:
    response = api.patch("ativo", {})

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"


def test_auditoria_com_valor_anterior_e_novo_sem_dados_sensiveis(api: Api) -> None:
    api.patch(
        "ativo",
        {
            "phone": "+5541988887777",
            "address": {
                "postalCode": "01001000",
                "street": "Praça da Sé",
                "district": "Sé",
                "city": "São Paulo",
                "state": "SP",
            },
        },
    )

    [event] = api.audit.events
    assert event.action is AuditAction.USER_PROFILE_UPDATED
    assert (event.resource_type, event.resource_id) == ("user", "ativo")
    assert event.correlation_id == "corr-1"
    assert set(event.metadata["fields"]) == {"phone", "address"}
    assert event.metadata["changes"]["phone"] == {
        "from": "+5541999990000",
        "to": "41988887777",
    }
    # O endereco nao vai em texto claro: so o nome do campo, sem valores.
    assert "address" not in event.metadata["changes"]
    assert "Praça da Sé" not in repr(event.metadata)
    assert "52998224725" not in repr(event.metadata)


def test_sem_token_retorna_401(api: Api) -> None:
    response = api.client.patch("/api/v1/users/me", json={"phone": "+5541988887777"})

    assert response.status_code == 401


def test_token_sem_usuario_retorna_401(api: Api) -> None:
    assert api.patch("sem-sub", {"phone": "+5541988887777"}).status_code == 401


def test_parametro_de_consulta_retorna_400(api: Api) -> None:
    response = api.client.patch(
        "/api/v1/users/me?x=1",
        json={"phone": "+5541988887777"},
        headers={"Authorization": "Bearer ativo"},
    )

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"


# --- Foto nova vinculada antes de gravar (SPEC-017, D5, T062) -------------------------


def test_foto_nova_e_vinculada_antes_de_gravar_e_traz_photo_status(api: Api) -> None:
    response = api.patch("ativo", {"photoFileId": "file-nova"})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["photoFileId"] == "file-nova"
    assert data["photoStatus"] == "verifying"
    assert api.links.calls == [("file-nova", "ativo")]
    assert api.user("ativo").photo_file_id == "file-nova"


def test_foto_removida_no_arquivos_responde_400_e_nada_muda(api: Api) -> None:
    api.links.error = InvalidFieldError("photoFileId")

    response = api.patch("ativo", {"photoFileId": "file-x", "phone": "+5541988887777"})

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "photoFileId"}
    user = api.user("ativo")
    assert user.photo_file_id is None
    assert user.phone == "+5541999990000"


def test_arquivos_indisponivel_no_vinculo_responde_503_e_nada_muda(api: Api) -> None:
    api.links.error = ProfilePhotoUnavailableError()

    response = api.patch("ativo", {"photoFileId": "file-nova"})

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.user("ativo").photo_file_id is None


def test_remover_a_foto_nao_chama_o_vinculo(api: Api) -> None:
    api.patch("ativo", {"photoFileId": None})

    assert api.links.calls == []


def test_fora_de_active_nao_vincula_a_foto(api: Api) -> None:
    response = api.patch("pendente", {"photoFileId": "file-nova"})

    assert response.status_code == 409
    assert api.links.calls == []

