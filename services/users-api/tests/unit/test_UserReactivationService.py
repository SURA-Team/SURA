"""Caso de uso da reativacao (SPEC-016, T023 e T036; research D2 a D4, ADR-056).

Estrutura Organizacional, Auth API e Chat sao dubles; o repositorio e o real, em SQLite.
As travas do PostgreSQL estao em `tests/integration/test_PostgresReactivation.py`.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.application.errors import (
    IdempotencyKeyReusedError,
    InvalidFieldError,
    JobTitleWithoutRolesError,
    PermissionDeniedError,
    ReactivationSupersededError,
    TemporaryPasswordUnavailableError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.application.ports.chat_member_sync import (
    ChatMemberState,
    ChatMemberStatus,
)
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.application.user_reactivation_service import UserReactivationService
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.domain.permissions import (
    USERS_REACTIVATE,
    GrantedPermission,
    Principal,
)
from users_api.domain.reactivation import ReactivatedUser, ReactivationRequest
from users_api.domain.registration import PersonalAddress, Registration
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    RoleModel,
    UserInactivationModel,
    UserModel,
    UserOfficialLinkHistoryModel,
    UserOfficialLinkModel,
    UserReactivationModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_reactivation_repository import (
    PostgresReactivationRepository,
)
from users_api.infrastructure.postgres_self_profile_repository import (
    PostgresSelfProfileRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory

START = datetime(2026, 12, 13, 14, 0, tzinfo=UTC)
INACTIVATED_AT = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
OLD_LINK = OfficialLinkIds("property-1", "sector-recepcao", "jt-recep")
NEW_LINK = OfficialLinkIds("property-2", "sector-governanca", "jt-camareira")
REACTIVATOR = Principal((GrantedPermission(USERS_REACTIVATE),), user_id="reativador")
PERSONAL_DATA = ("fabio@exemplo.com", "52998224725", "41999990000", "Rua das Flores", "80000000")


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


@dataclass
class Doubles:
    """Estrutura, Auth API e Chat numa linha do tempo so, para conferir a ordem.

    Estrutura so tem as consultas do vinculo: uma chamada sobre responsaveis de
    propriedade, ou a arvore de cargos, quebraria o teste (cenarios 1.2 e 2.5).
    """

    factory: sessionmaker[Session]
    events: list[str] = field(default_factory=list)
    link_error: Exception | None = None
    issue_errors: list[Exception] = field(default_factory=list)
    # Executado durante a emissao, para simular outro pedido ao mesmo tempo.
    during_issue: Callable[[], None] | None = None
    issued: list[tuple[str, str, str | None]] = field(default_factory=list)
    status_at_issue: list[str] = field(default_factory=list)
    chat: list[ChatMemberState] = field(default_factory=list)

    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        self.events.append("vinculo")
        if self.link_error is not None:
            raise self.link_error
        return self._names(property_id, sector_id, job_title_id)

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        self.events.append("nomes")
        return LinkNames(
            {i: f"nome {i}" for i in property_ids},
            {i: f"nome {i}" for i in sector_ids},
            {i: f"nome {i}" for i in job_title_ids},
        )

    def issue(self, user_id, idempotency_key, correlation_id, purpose=None) -> datetime:
        self.events.append("auth-api")
        self.issued.append((user_id, idempotency_key, purpose))
        with self.factory() as session:
            self.status_at_issue.append(session.get(UserModel, user_id).status)
        if self.during_issue is not None:
            action, self.during_issue = self.during_issue, None
            action()
        if self.issue_errors:
            raise self.issue_errors.pop(0)
        return START + timedelta(hours=24)

    def sync(self, state: ChatMemberState, correlation_id: str | None) -> None:
        with self.factory() as session:
            # Depois do commit: outra sessao ja ve a situacao nova.
            assert session.get(UserModel, state.user_id).status == "active"
        self.events.append("chat")
        self.chat.append(state)

    @staticmethod
    def _names(property_id, sector_id, job_title_id) -> OfficialLinkNames:
        return OfficialLinkNames(
            NamedRef(property_id, f"nome {property_id}"),
            NamedRef(sector_id, f"nome {sector_id}"),
            NamedRef(job_title_id, f"nome {job_title_id}"),
        )


@dataclass
class Harness:
    factory: sessionmaker[Session]
    doubles: Doubles
    audit: InMemoryAuditTrail
    clock: Clock

    def reactivate(
        self,
        key: str = "chave-1",
        link: OfficialLinkIds = NEW_LINK,
        user_id: str = "fabio",
        principal: Principal = REACTIVATOR,
    ) -> ReactivatedUser:
        service = UserReactivationService(
            PostgresReactivationRepository(self.factory),
            PostgresUserDirectory(self.factory),
            self.doubles,
            self.doubles,
            self.audit,
            self.doubles,
            clock=self.clock,
        )
        return service.reactivate(
            principal, ReactivationRequest(user_id, key, link), "token", "corr-1"
        )

    def state(self, user_id: str = "fabio") -> tuple[str, OfficialLinkIds, set[str]]:
        with self.factory() as session:
            link = session.get(UserOfficialLinkModel, user_id)
            roles = select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id)
            return (
                session.get(UserModel, user_id).status,
                OfficialLinkIds(link.property_id, link.sector_id, link.job_title_id),
                set(session.scalars(roles)),
            )

    def rows(self, model) -> list:
        with self.factory() as session:
            return list(session.scalars(select(model)))

    def actions(self) -> list[tuple[AuditAction, bool]]:
        return [(event.action, event.success) for event in self.audit.events]


BEFORE = ("inactive", OLD_LINK, {"recepcao", "admin"})
REQUESTED = (AuditAction.USER_REACTIVATION_REQUESTED, True)
REACTIVATED = (AuditAction.USER_REACTIVATED, True)
FAILED = (AuditAction.USER_REACTIVATED, False)


@pytest.fixture
def harness() -> Harness:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    email, cpf, phone, street, postal_code = PERSONAL_DATA
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="admin", name="Administrador", protected=True),
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="governanca", name="Governança", protected=False),
                UserModel(
                    id="fabio",
                    email=email,
                    status="inactive",
                    first_name="Fábio",
                    last_name="Souza",
                    cpf=cpf,
                    phone=phone,
                    address_street=street,
                    address_postal_code=postal_code,
                ),
                UserModel(id="adriana", email="adriana@exemplo.com", status="active"),
                # Inativada depois da troca da senha e antes de concluir o autocadastro.
                UserModel(id="bia", email="bia@exemplo.com", status="inactive"),
            ]
        )
        session.flush()
        session.add_all(
            [
                UserRoleModel(user_id="fabio", role_code="recepcao"),
                UserRoleModel(user_id="fabio", role_code="admin"),
                UserOfficialLinkModel(
                    user_id="fabio",
                    property_id=OLD_LINK.property_id,
                    sector_id=OLD_LINK.sector_id,
                    job_title_id=OLD_LINK.job_title_id,
                ),
                UserInactivationModel(
                    id="inativacao-1",
                    user_id="fabio",
                    reason="Desligamento",
                    requested_at=INACTIVATED_AT,
                    revoked_at=INACTIVATED_AT,
                ),
                JobTitleRoleModel(job_title_id="jt-camareira", role_code="governanca"),
                JobTitleRoleModel(job_title_id="jt-recep", role_code="recepcao"),
            ]
        )

    return Harness(factory, Doubles(factory), InMemoryAuditTrail(), Clock())


# Historia 1 ------------------------------------------------------------------------------


def test_Cenario1_1_OrdemDoD2EResposta(harness: Harness) -> None:
    user = harness.reactivate()

    assert harness.doubles.events == ["vinculo", "auth-api", "chat"]
    [reactivation] = harness.rows(UserReactivationModel)
    # A chave enviada a Auth API e o id da reativacao, e nao a chave do cliente.
    assert harness.doubles.issued == [("fabio", reactivation.id, "reactivation")]
    # ADR-056, item 2: inativo ate a confirmacao da Auth API.
    assert harness.doubles.status_at_issue == ["inactive"]
    assert harness.state() == ("active", NEW_LINK, {"governanca"})
    assert (user.user_id, user.name, user.reactivated_at) == ("fabio", "Fábio Souza", START)
    assert user.status == "active"
    assert user.link.property == NamedRef("property-2", "nome property-2")
    assert harness.doubles.chat == [
        ChatMemberState("fabio", ChatMemberStatus.ACTIVE, "property-2", START)
    ]


def test_Cenario1_2_MesmoVinculoDeAntesGeraHistoricoESemResponsabilidades(harness: Harness) -> None:
    """RN-USER-86, RN-USER-87 e RN-ORG-112: so a consulta do vinculo chega a Estrutura."""

    harness.reactivate(link=OLD_LINK)

    assert harness.state() == ("active", OLD_LINK, {"recepcao"})
    [previous] = harness.rows(UserOfficialLinkHistoryModel)
    assert (previous.property_id, previous.ended_by) == ("property-1", None)
    assert previous.ended_at.replace(tzinfo=UTC) == INACTIVATED_AT
    assert harness.doubles.events == ["vinculo", "auth-api", "chat"]


def test_Cenario1_3_AuditoriaComOAntesEODepoisSemDadosPessoais(harness: Harness) -> None:
    harness.reactivate()

    [reactivation] = harness.rows(UserReactivationModel)
    link = {
        "reactivationId": reactivation.id,
        "propertyId": "property-2",
        "sectorId": "sector-governanca",
        "jobTitleId": "jt-camareira",
    }
    requested, reactivated = harness.audit.events
    assert (requested.action, requested.metadata) == (AuditAction.USER_REACTIVATION_REQUESTED, link)
    assert reactivated.action is AuditAction.USER_REACTIVATED
    assert reactivated.metadata == link | {
        "previousStatus": "inactive",
        "newStatus": "active",
        "roles": ["governanca"],
    }
    for event in harness.audit.events:
        assert (event.user_id, event.resource_id, event.correlation_id, event.success) == (
            "reativador",
            "fabio",
            "corr-1",
            True,
        )
        text = json.dumps(event.metadata, ensure_ascii=False)
        assert not [value for value in (*PERSONAL_DATA, "Fábio") if value in text]


def test_Cenario1_4_PerfisSaoACopiaDosDoCargoSemOAdmin(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.add(JobTitleRoleModel(job_title_id="jt-camareira", role_code="recepcao"))

    harness.reactivate()

    assert harness.state()[2] == {"governanca", "recepcao"}


def test_Cenario1_5_SemOAutocadastroVoltaPendenteEConsegueConcluir(harness: Harness) -> None:
    """ADR-056, item 2 (revisao de 2026-12-14): situacao, historico, auditoria e Chat."""

    first = harness.reactivate(user_id="bia")

    assert (first.status, first.name) == ("registration_pending", None)
    assert harness.state("bia") == ("registration_pending", NEW_LINK, {"governanca"})
    [row] = harness.rows(UserReactivationModel)
    assert (row.previous_status, row.new_status) == ("inactive", "registration_pending")
    metadata = harness.audit.events[-1].metadata
    assert (metadata["previousStatus"], metadata["newStatus"]) == (
        "inactive",
        "registration_pending",
    )
    # O Chat so recebe o cadastro pendente em `completeMyRegistration` (SPEC-022).
    assert harness.doubles.events == ["vinculo", "auth-api"]

    address = PersonalAddress("80000000", "Rua das Flores", "Centro", "Curitiba", "PR", "10", None)
    PostgresSelfProfileRepository(harness.factory).complete(
        "bia",
        Registration("Bia", "Lima", "11144477735", "41988887777", address, None),
        START + timedelta(hours=1),
        lambda: None,
    )
    assert harness.state("bia") == ("active", NEW_LINK, {"governanca"})

    # A repeticao com a mesma chave devolve a resposta de antes, mesmo com o cadastro concluido.
    again = harness.reactivate(user_id="bia")
    assert (again.status, again.name) == ("registration_pending", None)
    assert harness.state("bia")[0] == "active"
    assert harness.actions() == [REQUESTED, REACTIVATED]


def test_Cenario1_5_ARetomadaDaPendenteMantemOCadastroPendente(harness: Harness) -> None:
    harness.doubles.issue_errors = [TemporaryPasswordUnavailableError()]
    with pytest.raises(TemporaryPasswordUnavailableError):
        harness.reactivate(user_id="bia")

    assert harness.reactivate(user_id="bia").status == "registration_pending"
    assert len({key for _, key, _ in harness.doubles.issued}) == 1


# Historia 2 ------------------------------------------------------------------------------


def test_Cenario2_1_UsuarioAtivoERecusadoSemChamarNinguem(harness: Harness) -> None:
    with pytest.raises(UserInvalidStateError):
        harness.reactivate(user_id="adriana")

    assert harness.doubles.events == []
    assert harness.rows(UserReactivationModel) == []
    assert harness.audit.events == []


def test_Cenario2_2_VinculoRecusadoMantemInativoSemGravar(harness: Harness) -> None:
    harness.doubles.link_error = InvalidFieldError("sectorId")

    with pytest.raises(InvalidFieldError):
        harness.reactivate()

    assert harness.state() == BEFORE
    assert harness.rows(UserReactivationModel) == []
    assert harness.doubles.issued == []


def test_Cenario2_2_CargoSemPerfilERecusadoDepoisDeEstrutura(harness: Harness) -> None:
    with pytest.raises(JobTitleWithoutRolesError):
        harness.reactivate(link=OfficialLinkIds("property-2", "sector-governanca", "sem-perfil"))

    assert harness.doubles.events == ["vinculo"]
    assert harness.state() == BEFORE
    assert harness.rows(UserReactivationModel) == []


@pytest.mark.parametrize(
    "principal",
    [
        Principal((), user_id="leitor"),
        Principal((GrantedPermission(USERS_REACTIVATE, "property"),), user_id="com-escopo"),
        Principal((GrantedPermission(USERS_REACTIVATE),), user_id=None),
    ],
    ids=["sem-permissao", "so-com-escopo", "sem-autor"],
)
def test_Cenario2_3_SemAPermissaoSemEscopoRecusaAntesDeTudo(
    harness: Harness, principal: Principal
) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        harness.reactivate(user_id="nao-existe", principal=principal)

    assert error.value.required_permission == USERS_REACTIVATE
    assert harness.doubles.events == []


def test_Cenario2_3_UsuarioInexistente(harness: Harness) -> None:
    with pytest.raises(UserNotFoundError):
        harness.reactivate(user_id="nao-existe")


def test_Cenario2_4_AuthApiForaMantemInativoEARepeticaoConcluiUmaVezSo(harness: Harness) -> None:
    harness.doubles.issue_errors = [TemporaryPasswordUnavailableError()]

    with pytest.raises(TemporaryPasswordUnavailableError):
        harness.reactivate()

    assert harness.state() == BEFORE
    assert harness.actions() == [REQUESTED, FAILED]
    [reactivation] = harness.rows(UserReactivationModel)
    assert harness.audit.events[-1].metadata == {
        "reactivationId": reactivation.id,
        "failure": "TemporaryPasswordUnavailableError",
    }

    harness.reactivate()

    assert harness.state() == ("active", NEW_LINK, {"governanca"})
    assert harness.actions() == [REQUESTED, FAILED, REACTIVATED]
    # A retomada usa a mesma chave na Auth API: nao ha segunda senha temporaria.
    assert [key for _, key, _ in harness.doubles.issued] == [reactivation.id] * 2


def test_Cenario2_4_EstruturaForaNaoGravaNada(harness: Harness) -> None:
    harness.doubles.link_error = StructureUnavailableError()

    with pytest.raises(StructureUnavailableError):
        harness.reactivate()

    assert harness.state() == BEFORE
    assert harness.rows(UserReactivationModel) == []
    assert harness.audit.events == []


def test_Cenario2_4_RepetirDepoisDeConcluidaDevolveOMesmoSemNovoEfeito(harness: Harness) -> None:
    first = harness.reactivate()
    harness.clock.now += timedelta(hours=1)

    again = harness.reactivate()

    assert again.reactivated_at.replace(tzinfo=UTC) == first.reactivated_at
    assert (again.user_id, again.name, again.link) == (first.user_id, first.name, first.link)
    assert harness.actions() == [REQUESTED, REACTIVATED]
    assert len(harness.doubles.issued) == len(harness.doubles.chat) == 1
    assert len(harness.rows(UserOfficialLinkHistoryModel)) == 1


def test_Cenario2_4_VinculoQueDeixouDeValerNaoRecusaARepeticao(harness: Harness) -> None:
    """A repeticao mostra o pedido ja aceito: so os nomes sao consultados de novo."""

    first = harness.reactivate()
    harness.doubles.link_error = InvalidFieldError("propertyId")

    assert harness.reactivate().link == first.link
    assert harness.doubles.events[-2:] == ["vinculo", "nomes"]


def test_Cenario2_2_VinculoInativadoDuranteAPendenciaRecusaARetomada(harness: Harness) -> None:
    """A pendente ainda nao devolveu o acesso: o vinculo precisa valer na retomada."""

    harness.doubles.issue_errors = [TemporaryPasswordUnavailableError()]
    with pytest.raises(TemporaryPasswordUnavailableError):
        harness.reactivate()
    harness.doubles.link_error = InvalidFieldError("sectorId")

    with pytest.raises(InvalidFieldError):
        harness.reactivate()

    assert harness.state() == BEFORE
    assert len(harness.doubles.issued) == 1

    # Com o setor de volta, a mesma chave conclui, sem segunda senha temporaria.
    harness.doubles.link_error = None
    harness.reactivate()

    assert harness.state() == ("active", NEW_LINK, {"governanca"})
    assert len({key for _, key, _ in harness.doubles.issued}) == 1


@pytest.mark.parametrize("concluded", [True, False], ids=["concluida", "pendente"])
def test_Cenario2_4_MesmaChaveComOutroVinculoERecusada(harness: Harness, concluded: bool) -> None:
    if concluded:
        harness.reactivate()
    else:
        harness.doubles.issue_errors = [TemporaryPasswordUnavailableError()]
        with pytest.raises(TemporaryPasswordUnavailableError):
            harness.reactivate()
    before, issued = harness.state(), len(harness.doubles.issued)

    with pytest.raises(IdempotencyKeyReusedError):
        harness.reactivate(link=OLD_LINK)

    assert harness.state() == before
    assert len(harness.doubles.issued) == issued


def test_Cenario2_4_OutraChaveSubstituiAPendente(harness: Harness) -> None:
    harness.doubles.issue_errors = [TemporaryPasswordUnavailableError()]
    with pytest.raises(TemporaryPasswordUnavailableError):
        harness.reactivate("chave-1")

    harness.reactivate("chave-2", link=OLD_LINK)

    rows = {row.idempotency_key: row for row in harness.rows(UserReactivationModel)}
    assert rows["chave-1"].superseded_at is not None and rows["chave-1"].confirmed_at is None
    assert rows["chave-2"].superseded_at is None and rows["chave-2"].confirmed_at is not None
    assert harness.doubles.issued[0][1] != harness.doubles.issued[1][1]
    # A chave substituida mostra a situacao atual.
    with pytest.raises(UserInvalidStateError):
        harness.reactivate("chave-1")


def test_Cenario2_4_PendenteSubstituidaNaConfirmacaoNaoGravaNada(harness: Harness) -> None:
    """Duas pessoas reativando ao mesmo tempo: a primeira responde 503 (research D2)."""

    harness.doubles.during_issue = lambda: harness.reactivate("chave-2", link=OLD_LINK)

    with pytest.raises(ReactivationSupersededError):
        harness.reactivate("chave-1")

    assert harness.state() == ("active", OLD_LINK, {"recepcao"})
    assert harness.actions() == [REQUESTED, REQUESTED, REACTIVATED]
    assert len(harness.doubles.chat) == 1


def test_Cenario2_4_PendenteVencidaGeraNovaEmissao(harness: Harness) -> None:
    harness.doubles.issue_errors = [TemporaryPasswordUnavailableError()]
    with pytest.raises(TemporaryPasswordUnavailableError):
        harness.reactivate()
    harness.clock.now += timedelta(hours=25)

    harness.reactivate()

    first, second = (key for _, key, _ in harness.doubles.issued)
    assert first != second
    [reactivation] = harness.rows(UserReactivationModel)
    assert reactivation.id == second
    assert harness.actions() == [REQUESTED, FAILED, REQUESTED, REACTIVATED]


def test_Cenario2_5_SemVinculoProprioReativaSemConsultarAArvoreDeCargos(harness: Harness) -> None:
    """ADR-056, item 6: o `reativador` nem existe no banco, e nao ha trava de cargo."""

    harness.reactivate()

    assert harness.state()[0] == "active"
    assert harness.doubles.events == ["vinculo", "auth-api", "chat"]
