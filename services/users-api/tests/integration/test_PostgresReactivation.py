"""Reativacao contra um PostgreSQL de verdade (SPEC-016, T010, T025 e T036; ADR-056).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic. Estrutura, Auth API e Chat sao dubles.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    IdempotencyKeyReusedError,
    JobTitleWithoutRolesError,
    ReactivationSupersededError,
    TemporaryPasswordUnavailableError,
    UserInvalidStateError,
)
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.application.user_reactivation_service import UserReactivationService
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import NamedRef, OfficialLinkNames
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

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 13, 14, 0, tzinfo=UTC)
LAST_INACTIVATION = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
OLD_LINK = OfficialLinkIds("property-1", "sector-recepcao", "jt-recep")
NEW_LINK = OfficialLinkIds("property-2", "sector-governanca", "camareira")
REACTIVATOR = Principal((GrantedPermission(USERS_REACTIVATE),), user_id="reativador")
BEFORE = ("inactive", OLD_LINK, {"recepcao", "admin"})

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="governanca", name="Governança", protected=False),
                UserModel(
                    id="fabio",
                    email="fabio@exemplo.com",
                    status="inactive",
                    first_name="Fábio",
                    last_name="Souza",
                ),
                # Ex-responsavel principal do Hotel Batel, sem vinculo gravado.
                UserModel(
                    id="gil",
                    email="gil@exemplo.com",
                    status="inactive",
                    first_name="Gil",
                    last_name="Moraes",
                ),
                # Inativada antes de concluir o autocadastro.
                UserModel(id="bia", email="bia@exemplo.com", status="inactive"),
            ]
        )
        session.flush()
        session.add_all(
            [
                # O `admin` vem da migration.
                UserRoleModel(user_id="fabio", role_code="admin"),
                UserRoleModel(user_id="fabio", role_code="recepcao"),
                UserOfficialLinkModel(
                    user_id="fabio",
                    property_id=OLD_LINK.property_id,
                    sector_id=OLD_LINK.sector_id,
                    job_title_id=OLD_LINK.job_title_id,
                ),
                JobTitleRoleModel(job_title_id="camareira", role_code="governanca"),
                JobTitleRoleModel(job_title_id="jt-recep", role_code="recepcao"),
                *(
                    UserInactivationModel(
                        id=f"inativacao-{index}",
                        user_id="fabio",
                        reason="Desligamento",
                        requested_at=requested_at,
                        revoked_at=requested_at,
                    )
                    for index, requested_at in enumerate(
                        (LAST_INACTIVATION, LAST_INACTIVATION - timedelta(days=90))
                    )
                ),
            ]
        )

    try:
        yield factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _request(
    key: str = "chave-1", link: OfficialLinkIds = NEW_LINK, user_id: str = "fabio"
) -> ReactivationRequest:
    return ReactivationRequest(user_id, key, link)


def _state(factory: sessionmaker[Session], user_id: str = "fabio") -> tuple:
    with factory() as session:
        link = session.get(UserOfficialLinkModel, user_id)
        roles = select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id)
        return (
            session.get(UserModel, user_id).status,
            OfficialLinkIds(link.property_id, link.sector_id, link.job_title_id),
            set(session.scalars(roles)),
        )


def _rows(factory: sessionmaker[Session], model) -> list:
    with factory() as session:
        return list(session.scalars(select(model)))


def _together(*actions: Callable[[], object]) -> list:
    """Roda as acoes ao mesmo tempo, em conexoes diferentes; a recusa vira o resultado."""

    barrier = Barrier(len(actions))

    def run(action: Callable[[], object]) -> object:
        barrier.wait()
        try:
            return action()
        except (ReactivationSupersededError, UserInvalidStateError) as exc:
            return exc

    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(run, actions))


# Repositorio -----------------------------------------------------------------------------


def test_PendenteNaoAlteraOUsuarioEEAchadaPelaChave(factory: sessionmaker[Session]) -> None:
    repository = PostgresReactivationRepository(factory)
    assert repository.check(_request(), NOW) is None

    pending = repository.prepare(_request(), "reativador", NOW)

    assert (pending.resumed, pending.confirmed, pending.link) == (False, False, NEW_LINK)
    assert _state(factory) == BEFORE
    assert _rows(factory, UserOfficialLinkHistoryModel) == []
    later = NOW + timedelta(hours=1)
    found = repository.check(_request(), later)
    assert found is not None
    assert (found.reactivation_id, found.resumed) == (pending.reactivation_id, True)
    assert repository.prepare(_request(), "reativador", later) == found
    assert len(_rows(factory, UserReactivationModel)) == 1


def test_OutraChaveMarcaAPendenteComoSubstituidaEElaNaoConfirma(
    factory: sessionmaker[Session],
) -> None:
    """Cenario 2.4: a confirmacao da substituida nao grava nada."""

    repository = PostgresReactivationRepository(factory)
    first = repository.prepare(_request("chave-1"), "reativador", NOW)
    second = repository.prepare(_request("chave-2"), "outra-pessoa", NOW + timedelta(minutes=1))

    with pytest.raises(ReactivationSupersededError):
        repository.confirm(first, NOW + timedelta(minutes=2))

    rows = {row.id: row for row in _rows(factory, UserReactivationModel)}
    assert rows[first.reactivation_id].superseded_at == NOW + timedelta(minutes=1)
    assert rows[second.reactivation_id].superseded_at is None
    assert _state(factory) == BEFORE


def test_ConfirmacaoGravaVinculoHistoricoPerfisESituacao(factory: sessionmaker[Session]) -> None:
    """Cenarios 1.2 e 1.4: o historico traz a data da ultima inativacao, sem autor."""

    repository = PostgresReactivationRepository(factory)
    pending = repository.prepare(_request(), "reativador", NOW)

    confirmed = repository.confirm(pending, NOW + timedelta(seconds=5))

    assert (confirmed.name, confirmed.roles, confirmed.repeated) == (
        "Fábio Souza",
        ("governanca",),
        False,
    )
    assert _state(factory) == ("active", NEW_LINK, {"governanca"})
    [previous] = _rows(factory, UserOfficialLinkHistoryModel)
    assert (previous.property_id, previous.sector_id, previous.job_title_id) == (
        "property-1",
        "sector-recepcao",
        "jt-recep",
    )
    assert (previous.ended_at, previous.ended_by) == (LAST_INACTIVATION, None)

    # Repetir a confirmacao nao muda nada e devolve o mesmo momento.
    again = repository.confirm(pending, NOW + timedelta(hours=2))
    assert (again.repeated, again.reactivated_at) == (True, NOW + timedelta(seconds=5))
    assert len(_rows(factory, UserOfficialLinkHistoryModel)) == 1


def test_ConfirmacaoRecusadaQuandoOUsuarioJaNaoEstaInativo(factory: sessionmaker[Session]) -> None:
    repository = PostgresReactivationRepository(factory)
    pending = repository.prepare(_request(), "reativador", NOW)
    with factory.begin() as session:
        session.get(UserModel, "fabio").status = "active"

    with pytest.raises(ReactivationSupersededError):
        repository.confirm(pending, NOW)

    assert _state(factory) == ("active", OLD_LINK, {"recepcao", "admin"})


def test_CargoQuePerdeuOsPerfisNaoConfirma(factory: sessionmaker[Session]) -> None:
    """RN-AUTH-12: o reativado sem perfil nao autenticaria (cenario 2.2)."""

    repository = PostgresReactivationRepository(factory)
    pending = repository.prepare(_request(), "reativador", NOW)
    with factory.begin() as session:
        session.delete(session.get(JobTitleRoleModel, ("camareira", "governanca")))

    with pytest.raises(JobTitleWithoutRolesError):
        repository.confirm(pending, NOW)

    assert _state(factory) == BEFORE


def test_PendenteVencidaDaMesmaChaveDaLugarAOutra(factory: sessionmaker[Session]) -> None:
    """Cenario 2.4: a chave e unica por usuario; a vencida sai, e a nova emite outra senha."""

    repository = PostgresReactivationRepository(factory)
    stale = repository.prepare(_request(), "reativador", NOW)
    later = NOW + timedelta(hours=24)

    assert repository.check(_request(), later) is None
    renewed = repository.prepare(_request(), "reativador", later)

    assert renewed.reactivation_id != stale.reactivation_id and not renewed.resumed
    assert [row.id for row in _rows(factory, UserReactivationModel)] == [renewed.reactivation_id]


def test_PedidosSimultaneosDeixamUmaPendenteSo(factory: sessionmaker[Session]) -> None:
    """Cenario 2.4: a trava por usuario serializa chaves iguais e diferentes."""

    repository = PostgresReactivationRepository(factory)

    same = _together(
        *[lambda: repository.prepare(_request("igual"), "reativador", NOW) for _ in range(4)]
    )
    assert len({pending.reactivation_id for pending in same}) == 1
    assert sorted(pending.resumed for pending in same) == [False, True, True, True]

    _together(
        *[
            lambda key=f"chave-{index}": repository.prepare(_request(key), "reativador", NOW)
            for index in range(4)
        ]
    )
    rows = _rows(factory, UserReactivationModel)
    assert len(rows) == 5
    assert len([row for row in rows if row.superseded_at is None]) == 1


def test_ConfirmacoesSimultaneasDaMesmaReativacaoTemUmEfeitoSo(
    factory: sessionmaker[Session],
) -> None:
    repository = PostgresReactivationRepository(factory)
    pending = repository.prepare(_request(), "reativador", NOW)

    results = _together(*[lambda: repository.confirm(pending, NOW) for _ in range(4)])

    assert sorted(result.repeated for result in results) == [False, True, True, True]
    assert len(_rows(factory, UserOfficialLinkHistoryModel)) == 1
    assert _state(factory) == ("active", NEW_LINK, {"governanca"})


# Reativacao inteira ----------------------------------------------------------------------


@dataclass
class Doubles:
    """Estrutura so com a consulta do vinculo: nenhuma chamada sobre responsaveis existe."""

    structure_error: Exception | None = None
    issue_errors: list[Exception] = field(default_factory=list)
    issued: list[tuple[str, str | None]] = field(default_factory=list)
    chat: list[object] = field(default_factory=list)

    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        if self.structure_error is not None:
            raise self.structure_error
        return OfficialLinkNames(
            NamedRef(property_id, property_id),
            NamedRef(sector_id, sector_id),
            NamedRef(job_title_id, job_title_id),
        )

    def issue(self, user_id, idempotency_key, correlation_id, purpose=None) -> datetime:
        self.issued.append((idempotency_key, purpose))
        if self.issue_errors:
            raise self.issue_errors.pop(0)
        return NOW + timedelta(hours=24)

    def sync(self, state, correlation_id: str | None) -> None:
        self.chat.append(state)


@dataclass
class Flow:
    factory: sessionmaker[Session]
    doubles: Doubles = field(default_factory=Doubles)
    audit: InMemoryAuditTrail = field(default_factory=InMemoryAuditTrail)

    def run(self, *args, **kwargs) -> ReactivatedUser:
        return UserReactivationService(
            PostgresReactivationRepository(self.factory),
            PostgresUserDirectory(self.factory),
            self.doubles,
            self.doubles,
            self.audit,
            self.doubles,
            clock=lambda: NOW,
        ).reactivate(REACTIVATOR, _request(*args, **kwargs), "token", "corr-1")

    def concluded_events(self) -> list[bool]:
        return [e.success for e in self.audit.events if e.action is AuditAction.USER_REACTIVATED]


def test_Cenario1_2_MesmoVinculoDeAntesEGilSemResponsabilidade(
    factory: sessionmaker[Session],
) -> None:
    flow = Flow(factory)

    flow.run(link=OLD_LINK)
    flow.run(user_id="gil")

    assert _state(factory) == ("active", OLD_LINK, {"recepcao"})
    assert _state(factory, "gil") == ("active", NEW_LINK, {"governanca"})
    # Gil nao tinha vinculo gravado: so o de Fabio foi encerrado.
    [previous] = _rows(factory, UserOfficialLinkHistoryModel)
    assert (previous.user_id, previous.property_id) == ("fabio", "property-1")


def test_Cenario1_3_HistoricoFuncionalComOAntesEODepois(factory: sessionmaker[Session]) -> None:
    """ADR-029, RN-ORG-148 e RN-ORG-150: a propria `user_reactivations` e o historico."""

    Flow(factory).run()

    [row] = _rows(factory, UserReactivationModel)
    assert (row.previous_status, row.new_status) == ("inactive", "active")
    assert (row.requested_at, row.confirmed_at, row.superseded_at) == (NOW, NOW, None)
    assert (row.requested_by, row.property_id, row.sector_id, row.job_title_id) == (
        "reativador",
        "property-2",
        "sector-governanca",
        "camareira",
    )


def test_Cenario1_4_SoOsPerfisDoNovoCargo(factory: sessionmaker[Session]) -> None:
    flow = Flow(factory)

    flow.run()

    assert _state(factory)[2] == {"governanca"}
    [row] = _rows(factory, UserReactivationModel)
    assert flow.doubles.issued == [(row.id, "reactivation")]


def test_Cenario1_5_SemOAutocadastroVoltaPendenteEConclui(factory: sessionmaker[Session]) -> None:
    """ADR-056, item 2 (revisao de 2026-12-14)."""

    user = Flow(factory).run(user_id="bia")

    assert (user.status, user.name) == ("registration_pending", None)
    assert _state(factory, "bia") == ("registration_pending", NEW_LINK, {"governanca"})
    [row] = _rows(factory, UserReactivationModel)
    assert (row.previous_status, row.new_status) == ("inactive", "registration_pending")

    address = PersonalAddress("80000000", "Rua das Flores", "Centro", "Curitiba", "PR", "10", None)
    PostgresSelfProfileRepository(factory).complete(
        "bia",
        Registration("Bia", "Lima", "11144477735", "41988887777", address, None),
        NOW,
        lambda: None,
    )

    assert _state(factory, "bia") == ("active", NEW_LINK, {"governanca"})


def test_Cenario2_4_FalhasNaoMudamNadaEARepeticaoConcluiUmaVezSo(
    factory: sessionmaker[Session],
) -> None:
    flow = Flow(factory)
    flow.doubles.structure_error = StructureUnavailableError()
    with pytest.raises(StructureUnavailableError):
        flow.run()
    assert _rows(factory, UserReactivationModel) == []

    flow.doubles.structure_error = None
    flow.doubles.issue_errors = [TemporaryPasswordUnavailableError()]
    with pytest.raises(TemporaryPasswordUnavailableError):
        flow.run()
    assert _state(factory) == BEFORE
    assert flow.concluded_events() == [False]

    first, again = flow.run(), flow.run()

    assert again == first
    assert flow.concluded_events() == [False, True]
    assert len(flow.doubles.issued) == 2 and len(set(flow.doubles.issued)) == 1
    assert len(flow.doubles.chat) == 1
    with pytest.raises(IdempotencyKeyReusedError):
        flow.run(link=OLD_LINK)
    with pytest.raises(UserInvalidStateError):
        flow.run("outra-chave")


def test_Cenario2_4_DuasPessoasAoMesmoTempoConcluemUmaReativacao(
    factory: sessionmaker[Session],
) -> None:
    flow = Flow(factory)

    results = _together(lambda: flow.run("chave-1"), lambda: flow.run("chave-2", link=OLD_LINK))

    [refused] = [result for result in results if not isinstance(result, ReactivatedUser)]
    assert isinstance(refused, ReactivationSupersededError | UserInvalidStateError)
    [confirmed] = [row for row in _rows(factory, UserReactivationModel) if row.confirmed_at]
    assert _state(factory)[1].property_id == confirmed.property_id
    assert flow.concluded_events() == [True]
