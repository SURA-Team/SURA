"""`getUser` e `listUsers` do contrato de Usuarios (TASK-USER-006).

Estrutura Organizacional entra por um fake do `StructureDirectory` (ADR-021), como na
TASK-USER-005. O escopo do ADR-007 esta em `test_user_queries_scope_contract.py`
(SPEC-020).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from openapi_support import assert_matches, component_schema
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sura_common.contract_testing import assert_matches_contract

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_official_link_repository,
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
from users_api.domain.permissions import (
    PERSONAL_DATA_READ,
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
        if access_token == "pode-ler-pessoais":
            return Principal(
                (GrantedPermission(USERS_READ), GrantedPermission(PERSONAL_DATA_READ)),
                user_id="user-ana",
            )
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
                cpf="52998224725",
                phone="41999998888",
                address_postal_code="80010000",
                address_street="Rua XV de Novembro",
                address_district="Centro",
                address_city="Curitiba",
                address_state="PR",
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
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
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
            # A propria Ana consulta: ve os proprios dados completos (ADR-055).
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


# Dados pessoais no detalhe (TASK-USER-032) ------------------------------------------


def test_detalhe_com_personal_data_read_devolve_cpf_e_endereco(api: Api) -> None:
    data = api.get(f"{PATH}/user-bruno", token="pode-ler-pessoais").json()["data"]

    assert data["cpf"] == "52998224725"
    assert data["address"] == {
        "postalCode": "80010000",
        "street": "Rua XV de Novembro",
        "district": "Centro",
        "city": "Curitiba",
        "state": "PR",
    }
    assert data["documentFileIds"] == []


def test_detalhe_com_personal_data_read_devolve_email_e_telefone_sem_mascara(api: Api) -> None:
    body = api.get(f"{PATH}/user-bruno", token="pode-ler-pessoais").json()

    assert_matches(body, "UserDetailEnvelope")
    assert body["data"]["email"] == "user-bruno@exemplo.com"
    assert body["data"]["phone"] == "41999998888"
    assert not MASKED & set(body["data"])


# Dados mascarados (SPEC-015, cenarios 3.1, 3.2 e 3.7; FR-026; ADR-055) ----------------

RESTRICTED = {"cpf", "email", "phone", "address"}
MASKED = {"maskedCpf", "maskedEmail", "maskedPhone"}


def _item(api: Api, user_id: str, token: str = "pode-ler") -> dict:
    """O item de `user_id` em `listUsers`, conferido com o contrato."""

    [item] = [
        item for item in api.get(token=token).json()["data"]["items"] if item["id"] == user_id
    ]
    assert_matches(item, "User")
    return item


def _detail(api: Api, user_id: str, token: str = "pode-ler") -> dict:
    """O usuario em `getUser`, conferido com o contrato."""

    body = api.get(f"{PATH}/{user_id}", token=token).json()
    assert_matches(body, "UserDetailEnvelope")
    return body["data"]


@pytest.mark.parametrize("read", [_detail, _item], ids=["detalhe", "lista"])
def test_sem_personal_data_read_os_dados_de_outra_pessoa_saem_mascarados(api: Api, read) -> None:
    data = read(api, "user-bruno")

    assert not RESTRICTED & set(data)
    assert {name: data[name] for name in MASKED} == {
        "maskedCpf": "***.982.247-**",
        "maskedEmail": "u***@exemplo.com",
        "maskedPhone": "(41) *****-8888",
    }
    assert data["documentFileIds"] == []


@pytest.mark.parametrize("path", [f"{PATH}/user-bruno", PATH], ids=["detalhe", "lista"])
def test_sem_personal_data_read_o_dado_completo_nao_aparece_em_nenhum_ponto(
    api: Api, path: str
) -> None:
    text = api.get(path).text

    for value in ("52998224725", "41999998888", "user-bruno@exemplo.com", "Rua XV", "80010000"):
        assert value not in text


def test_telefone_fixo_sai_com_a_mascara_de_dez_digitos(api: Api) -> None:
    with api.factory.begin() as session:
        session.get(UserModel, "user-bruno").phone = "4133334444"

    assert _detail(api, "user-bruno")["maskedPhone"] == "(41) ****-4444"


@pytest.mark.parametrize("read", [_detail, _item], ids=["detalhe", "lista"])
def test_campo_mascarado_e_omitido_quando_o_dado_nao_existe(api: Api, read) -> None:
    data = read(api, "admin-inicial")

    assert data["maskedEmail"] == "a***@exemplo.com"
    assert not {"maskedCpf", "maskedPhone"} & set(data)


def test_lista_com_personal_data_read_devolve_os_campos_completos(api: Api) -> None:
    data = _item(api, "user-bruno", "pode-ler-pessoais")

    assert (data["cpf"], data["email"], data["phone"]) == (
        "52998224725",
        "user-bruno@exemplo.com",
        "41999998888",
    )
    assert not MASKED & set(data)
    # O endereco so sai no detalhe.
    assert "address" not in data


def test_a_propria_pessoa_ve_os_proprios_dados_completos_sem_a_permissao(api: Api) -> None:
    with api.factory.begin() as session:
        ana = session.get(UserModel, "user-ana")
        ana.cpf, ana.phone = "11144477735", "41988887777"
        ana.address_postal_code, ana.address_street = "80010000", "Rua XV de Novembro"
        ana.address_district, ana.address_city, ana.address_state = "Centro", "Curitiba", "PR"

    detail, item = _detail(api, "user-ana"), _item(api, "user-ana")

    for data in (detail, item):
        assert (data["cpf"], data["email"], data["phone"]) == (
            "11144477735",
            "user-ana@exemplo.com",
            "41988887777",
        )
        assert not MASKED & set(data)
    assert detail["address"]["street"] == "Rua XV de Novembro"
    assert "address" not in item


INACTIVATION_REASON = "Pedido de desligamento do colaborador."


def _inactive_with_personal_data(api: Api) -> None:
    """A Carla, inativa, com motivo registrado, CPF, telefone e endereco."""

    with api.factory.begin() as session:
        carla = session.get(UserModel, "user-carla")
        carla.cpf, carla.phone = "11144477735", "41988887777"
        carla.address_postal_code, carla.address_street = "80010000", "Rua XV de Novembro"
        carla.address_district, carla.address_city, carla.address_state = "Centro", "Curitiba", "PR"
        session.add(
            UserInactivationModel(
                id="inativacao-1",
                user_id="user-carla",
                reason=INACTIVATION_REASON,
                requested_at=datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
                revoked_at=datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
            )
        )


def test_inativo_sai_com_o_motivo_sem_vinculo_e_mascarado_sem_personal_data_read(
    api: Api,
) -> None:
    # Cenario 3.3 e D16: o servidor segue a regra do contrato tambem no inativo.
    _inactive_with_personal_data(api)

    data = _detail(api, "user-carla")

    assert data["status"] == "inactive"
    assert data["inactivationReason"] == INACTIVATION_REASON
    assert not {"officialLink", "manager"} & set(data)
    assert not RESTRICTED & set(data)
    assert {name: data[name] for name in MASKED} == {
        "maskedCpf": "***.444.777-**",
        "maskedEmail": "u***@exemplo.com",
        "maskedPhone": "(41) *****-7777",
    }


def test_inativo_com_personal_data_read_sai_com_os_dados_completos_e_o_endereco(
    api: Api,
) -> None:
    # D16: quem esconde os dados restritos do inativo e a tela, e nao a resposta.
    _inactive_with_personal_data(api)

    data = _detail(api, "user-carla", "pode-ler-pessoais")

    assert data["inactivationReason"] == INACTIVATION_REASON
    assert not {"officialLink", "manager"} & set(data)
    assert not MASKED & set(data)
    assert (data["cpf"], data["email"], data["phone"]) == (
        "11144477735",
        "user-carla@exemplo.com",
        "41988887777",
    )
    assert data["address"]["street"] == "Rua XV de Novembro"


def _nameless_inviter(api: Api, inviter_id: str) -> None:
    """O convidado `conv-1` passa a ter sido convidado por `inviter_id`, sem nome."""

    with api.factory.begin() as session:
        inviter = session.get(UserModel, inviter_id)
        inviter.first_name = inviter.last_name = None
        session.get(UserModel, "conv-1").invited_by = inviter_id


@pytest.mark.parametrize("read", [_detail, _item], ids=["detalhe", "lista"])
@pytest.mark.parametrize(
    ("inviter_id", "token", "expected"),
    [
        ("user-bruno", "pode-ler", "u***@exemplo.com"),
        ("user-bruno", "pode-ler-pessoais", "user-bruno@exemplo.com"),
        # A Ana consulta e foi ela quem convidou: o e-mail e o dela.
        ("user-ana", "pode-ler", "user-ana@exemplo.com"),
    ],
    ids=["sem-permissao", "com-permissao", "a-propria-pessoa"],
)
def test_email_de_quem_convidou_sem_nome_segue_a_mesma_regra(
    api: Api, read, inviter_id: str, token: str, expected: str
) -> None:
    _nameless_inviter(api, inviter_id)

    data = read(api, "conv-1", token)

    assert data["invitation"]["invitedBy"] == {"id": inviter_id, "name": expected}


def test_convidado_que_ve_o_proprio_detalhe_nao_ve_o_email_de_quem_o_convidou(api: Api) -> None:
    _nameless_inviter(api, "user-bruno")
    with api.factory.begin() as session:
        # A Ana, que consulta, passa a ser a convidada.
        ana = session.get(UserModel, "user-ana")
        ana.status, ana.invited_by = "invited", "user-bruno"
        ana.invitation_sent_at, ana.invitation_expires_at = PAST, FUTURE

    data = _detail(api, "user-ana")

    assert data["email"] == "user-ana@exemplo.com"
    assert data["invitation"]["invitedBy"]["name"] == "u***@exemplo.com"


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


# A permissao com escopo esta em `test_user_queries_scope_contract.py` (SPEC-020).
def test_detalhe_sem_permissao_retorna_403(api: Api) -> None:
    response = api.get(f"{PATH}/user-ana", "sem-permissao")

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


# Lista -------------------------------------------------------------------------------
# Visiveis sem filtro, por nome: Ana Prado, Bruno Carvalho, Zeca Admin e, sem nome, por id,
# conv-1, conv-vencido e user-pend. Ficam de fora a Carla (inativa) e o conv-pendente.
DEFAULT_ORDER = ["user-ana", "user-bruno", "admin-inicial", "conv-1", "conv-vencido", "user-pend"]


def _ids(response) -> list[str]:
    assert response.status_code == 200, response.json()
    return [item["id"] for item in response.json()["data"]["items"]]


# Criterio 1


@pytest.mark.parametrize("text", ["prado", "PRADO", "Ana Pr"])
def test_busca_por_nome_devolve_quem_contem_o_texto_sem_diferenciar_maiusculas(api: Api, text: str) -> None:
    assert _ids(api.get(search=text)) == ["user-ana"]


# Busca sem revelar o e-mail (SPEC-015, cenario 1.8; ADR-055, item 5).


@pytest.mark.parametrize(
    ("text", "expected"), [("prado", ["user-ana"]), ("conv-1@", ["conv-1"])], ids=["nome", "email"]
)
def test_com_personal_data_read_a_busca_encontra_pelo_nome_e_pelo_email(
    api: Api, text: str, expected: list[str]
) -> None:
    assert _ids(api.get(token="pode-ler-pessoais", search=text)) == expected


@pytest.mark.parametrize(
    "text",
    ["conv-1@", "exemplo.com", "user-ana@exemplo.com"],
    ids=["convidado", "dominio", "o-proprio-email"],
)
def test_sem_personal_data_read_a_busca_nao_procura_no_email_nem_conta(api: Api, text: str) -> None:
    response = api.get(search=text)

    assert _ids(response) == []
    assert response.json()["data"]["pagination"]["totalItems"] == 0


def test_busca_trata_curingas_como_texto(api: Api) -> None:
    assert _ids(api.get(search="%")) == []
    assert _ids(api.get(search="_")) == []


# Criterio 2


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"status": "active"}, ["user-ana", "user-bruno", "admin-inicial"]),
        ({"role": "admin"}, ["user-ana", "admin-inicial"]),
        ({"propertyId": "property-1"}, ["user-ana", "user-pend"]),
        ({"sectorId": "sector-kitchen"}, ["user-bruno", "conv-1", "conv-vencido"]),
        ({"jobTitleId": "jt-recep"}, ["user-ana", "user-pend"]),
        ({"createdFrom": "2026-10-05"}, ["user-bruno", "conv-1", "conv-vencido", "user-pend"]),
        ({"createdTo": "2026-09-30"}, ["admin-inicial"]),
        ({"createdFrom": "2026-10-01", "createdTo": "2026-10-01"}, ["user-ana"]),
    ],
    ids=["status", "role", "propriedade", "setor", "cargo", "desde", "ate-inclusive", "um-dia"],
)
def test_cada_filtro_restringe_ao_valor_escolhido(api: Api, params: dict, expected: list[str]) -> None:
    assert _ids(api.get(**params)) == expected


def test_filtros_se_combinam(api: Api) -> None:
    filters = {"propertyId": "property-2", "search": "conv-1"}

    assert _ids(api.get(token="pode-ler-pessoais", **filters)) == ["conv-1"]


def test_admins_ativos_sao_contados_pelo_total(api: Api) -> None:
    pagination = api.get(role="admin", status="active").json()["data"]["pagination"]

    assert pagination["totalItems"] == 2


# Criterio 3


def test_sem_filtro_de_situacao_inativos_nao_sao_devolvidos(api: Api) -> None:
    assert _ids(api.get()) == DEFAULT_ORDER


def test_inativos_aparecem_com_o_filtro_de_situacao_e_sem_vinculo(api: Api) -> None:
    response = api.get(status="inactive")

    assert _ids(response) == ["user-carla"]
    assert "officialLink" not in response.json()["data"]["items"][0]


# "Convite pendente" numa so consulta (SPEC-015, cenarios 1.3 e 1.5; FR-004 e SC-004).


@pytest.mark.parametrize("page_size", ["20", "1"])
def test_convite_pendente_junta_convidado_e_expirado_com_total_exato(
    api: Api, page_size: str
) -> None:
    response = api.get(status="pendingInvitation", pageSize=page_size)

    assert _ids(response) == ["conv-1", "conv-vencido"][: int(page_size)]
    assert response.json()["data"]["pagination"]["totalItems"] == 2


def test_convite_pendente_mantem_a_situacao_de_cada_usuario(api: Api) -> None:
    items = api.get(status="pendingInvitation").json()["data"]["items"]

    # O agregado so existe no filtro: `User.status` segue o `UserStatus` do contrato.
    for item in items:
        assert_matches(item, "User")
    assert [item["status"] for item in items] == ["invited", "invitation_expired"]


def test_todo_valor_do_filtro_do_contrato_e_aceito(api: Api) -> None:
    schema = component_schema("UserStatusFilter")
    accepted = [value for value in schema["enum"] if api.get(status=value).status_code == 200]
    assert_matches_contract(accepted, schema["enum"], schema, "UserStatusFilter")


def test_sem_situacao_aparecem_o_convite_cancelado_e_o_bloqueado_e_nenhum_inativo(api: Api) -> None:
    with api.factory.begin() as session:
        session.get(UserModel, "conv-1").status = "invitation_cancelled"
        session.get(UserModel, "user-bruno").status = "blocked"

    response = api.get()

    assert _ids(response) == DEFAULT_ORDER
    statuses = {item["id"]: item["status"] for item in response.json()["data"]["items"]}
    assert (statuses["conv-1"], statuses["user-bruno"]) == ("invitation_cancelled", "blocked")
    assert "inactive" not in statuses.values()


def test_filtro_de_vinculo_nao_encontra_o_inativo(api: Api) -> None:
    assert _ids(api.get(status="inactive", propertyId="property-1")) == []


# Criterio 6


def test_resposta_informa_pagina_tamanho_total_de_itens_e_total_de_paginas(api: Api) -> None:
    response = api.get(page="2", pageSize="2")

    assert _ids(response) == ["admin-inicial", "conv-1"]
    assert response.json()["data"]["pagination"] == {
        "page": 2,
        "pageSize": 2,
        "totalItems": 6,
        "totalPages": 3,
    }


def test_pagina_padrao_e_1_com_20_itens(api: Api) -> None:
    assert api.get().json()["data"]["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 6,
        "totalPages": 1,
    }


def test_pagina_alem_da_ultima_devolve_a_ultima(api: Api) -> None:
    response = api.get(page="9", pageSize="4")

    assert _ids(response) == ["conv-vencido", "user-pend"]
    assert response.json()["data"]["pagination"]["page"] == 2


def test_lista_vazia_nao_consulta_estrutura(api: Api) -> None:
    response = api.get(search="ninguem")

    assert response.json()["data"] == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
    }
    assert api.structure.calls == []


# Ordenacao e convidados


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        (
            {"sortOrder": "desc"},
            ["admin-inicial", "user-bruno", "user-ana", "conv-1", "conv-vencido", "user-pend"],
        ),
        (
            {"sortBy": "createdAt"},
            ["admin-inicial", "user-ana", "user-bruno", "user-pend", "conv-1", "conv-vencido"],
        ),
        (
            {"sortBy": "createdAt", "sortOrder": "desc"},
            ["conv-1", "conv-vencido", "user-pend", "user-bruno", "user-ana", "admin-inicial"],
        ),
    ],
    ids=["nome-desc", "cadastro-asc", "cadastro-desc"],
)
def test_ordenacao(api: Api, params: dict, expected: list[str]) -> None:
    assert _ids(api.get(**params)) == expected


def test_convidados_sem_nome_ficam_no_fim_da_ordem_por_nome_nos_dois_sentidos(api: Api) -> None:
    nameless = ["conv-1", "conv-vencido", "user-pend"]

    assert _ids(api.get(sortOrder="asc"))[-3:] == nameless
    assert _ids(api.get(sortOrder="desc"))[-3:] == nameless


def test_item_da_lista_e_o_user_do_contrato_sem_gestor(api: Api) -> None:
    items = {item["id"]: item for item in api.get().json()["data"]["items"]}

    assert items["user-ana"]["officialLink"]["property"] == {"id": "property-1", "name": "Sede Curitiba"}
    assert "manager" not in items["user-ana"]
    assert "name" not in items["conv-1"]
    assert items["conv-1"]["invitation"]["invitedBy"] == {"id": "user-ana", "name": "Ana Prado"}
    assert "officialLink" not in items["admin-inicial"]


def test_lista_expira_antes_os_convites_vencidos(api: Api) -> None:
    assert _ids(api.get(status="invitation_expired")) == ["conv-vencido"]
    assert _ids(api.get(status="invited")) == ["conv-1"]


def test_nomes_da_pagina_sao_buscados_numa_chamada_com_o_token(api: Api) -> None:
    api.get()

    assert api.structure.calls == [
        (
            ["property-1", "property-2"],
            ["sector-kitchen", "sector-reception"],
            ["jt-cook", "jt-recep"],
            "pode-ler",
            "corr-1",
        )
    ]


# Erros da lista


@pytest.mark.parametrize(
    ("params", "field_name"),
    [
        ({"extra": "1"}, "extra"),
        ({"pageSize": "101"}, "pageSize"),
        ({"pageSize": "0"}, "pageSize"),
        ({"page": "0"}, "page"),
        ({"search": ""}, "search"),
        ({"status": "deleted"}, "status"),
        ({"role": "Admin"}, "role"),
        ({"sortBy": "email"}, "sortBy"),
        ({"sortOrder": "up"}, "sortOrder"),
        ({"createdFrom": "2026-13-01"}, "createdFrom"),
        ({"createdFrom": "2026-10-02", "createdTo": "2026-10-01"}, "createdFrom"),
    ],
    ids=[
        "desconhecido",
        "pagina-acima-do-maximo",
        "pagina-zero-itens",
        "pagina-zero",
        "busca-vazia",
        "situacao",
        "perfil",
        "ordenacao",
        "sentido",
        "data-invalida",
        "desde-depois-de-ate",
    ],
)
def test_parametro_invalido_na_lista_retorna_400(api: Api, params: dict, field_name: str) -> None:
    response = api.get(**params)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field_name}


def test_parametro_repetido_na_lista_retorna_400(api: Api) -> None:
    response = api.client.get(
        f"{PATH}?status=active&status=inactive", headers={"Authorization": "Bearer pode-ler"}
    )

    assert response.status_code == 400


def test_estrutura_indisponivel_na_lista_retorna_503(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.get()

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


def test_lista_sem_permissao_retorna_403(api: Api) -> None:
    response = api.get(token="sem-permissao")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": USERS_READ}
