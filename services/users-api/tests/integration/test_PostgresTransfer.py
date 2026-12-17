"""Transferencia contra um PostgreSQL de verdade (TASK-USER-017).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    UserInvalidStateError,
    UserLinkChangedError,
)
from users_api.application.user_transfer_service import UserTransferService
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.domain.permissions import (
    USERS_TRANSFER,
    GrantedPermission,
    Principal,
)
from users_api.domain.property_managers import PropertyManagerChangeResult
from users_api.domain.transfer import TransferRequest
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    RoleModel,
    UserModel,
    UserOfficialLinkHistoryModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
TARGET = OfficialLinkIds("property-2", "sector-kitchen", "jt-cozinheiro")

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
                RoleModel(code="cozinha", name="Cozinha", protected=False),
                UserModel(id="recep", email="recep@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add_all(
            [
                UserRoleModel(user_id="recep", role_code="admin"),
                UserRoleModel(user_id="recep", role_code="recepcao"),
                UserOfficialLinkModel(
                    user_id="recep",
                    property_id="property-1",
                    sector_id="sector-reception",
                    job_title_id="jt-recep",
                ),
            ]
        )

    try:
        yield factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _state(factory: sessionmaker[Session]) -> tuple:
    with factory() as session:
        link = session.get(UserOfficialLinkModel, "recep")
        roles = set(session.scalars(select(UserRoleModel.role_code).where(UserRoleModel.user_id == "recep")))
        history = list(session.scalars(select(UserOfficialLinkHistoryModel)))
        return (link.property_id, link.sector_id, link.job_title_id), roles, history


def test_GravaOVinculoNovoOHistoricoEOsPerfisMantendoOAdmin(factory: sessionmaker[Session]) -> None:
    repository = PostgresTransferRepository(factory)
    subject = repository.subject("recep")

    result = repository.transfer(
        subject, TARGET, frozenset({"admin", "cozinha"}), "admin-1", NOW, lambda _: None
    )

    link, roles, [previous] = _state(factory)
    assert link == ("property-2", "sector-kitchen", "jt-cozinheiro")
    assert roles == {"admin", "cozinha"}
    assert (previous.job_title_id, previous.ended_by, previous.ended_at) == ("jt-recep", "admin-1", NOW)
    assert result.roles_changed


def test_FalhaAntesDaConfirmacaoNaoAlteraNada(factory: sessionmaker[Session]) -> None:
    repository = PostgresTransferRepository(factory)
    subject = repository.subject("recep")

    def fail(_):
        raise AuthorizationCacheUnavailableError

    with pytest.raises(AuthorizationCacheUnavailableError):
        repository.transfer(subject, TARGET, frozenset({"admin", "cozinha"}), "admin-1", NOW, fail)

    link, roles, history = _state(factory)
    assert link == ("property-1", "sector-reception", "jt-recep")
    assert roles == {"admin", "recepcao"}
    assert history == []


# SPEC-018: vinculo esperado sob mudanca simultanea ----------------------------------------
#
# Duas pessoas transferem `recep` a partir da mesma tela, com o mesmo vinculo esperado. A
# conferencia do vinculo acontece antes das consultas a Estrutura; a gravacao confere de novo,
# com a trava do usuario, e a segunda transferencia nao parte do vinculo que a primeira gravou.

ORIGIN = OfficialLinkIds("property-1", "sector-reception", "jt-recep")
WAIT_SECONDS = 15


class _Dependencies:
    """Estrutura, Auth API, responsaveis e Chat de uma transferencia, sem rede."""

    def __init__(
        self,
        on_structure: Callable[[], None] = lambda: None,
        before_commit: Callable[[], None] = lambda: None,
    ) -> None:
        self._on_structure = on_structure
        self._before_commit = before_commit
        self.invalidations = 0
        self.applied = 0

    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        # Aqui o vinculo esperado ja foi conferido, e nada foi gravado ainda.
        self._on_structure()
        return OfficialLinkNames(
            NamedRef(property_id, "Propriedade"), NamedRef(sector_id, "Setor"), NamedRef(job_title_id, "Cargo")
        )

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        return LinkNames({}, {}, {}, managers={})

    def names_by_ids(self, user_ids):  # pragma: no cover - sem responsaveis a nomear
        return {}

    def ancestors(self, job_title_id, access_token, correlation_id):  # pragma: no cover - `admin`
        raise AssertionError("Quem tem o `admin` nao depende da arvore de cargos")

    def invalidate_users(self, user_ids, correlation_id) -> None:
        self.invalidations += 1
        if self.invalidations == 1:
            self._before_commit()

    def check(self, change, correlation_id) -> PropertyManagerChangeResult:
        return PropertyManagerChangeResult()

    def apply(self, operation_id, change, correlation_id) -> PropertyManagerChangeResult:
        self.applied += 1
        return PropertyManagerChangeResult()

    def sync(self, state, correlation_id) -> None:
        pass


def _transfer_to(
    factory: sessionmaker[Session],
    property_id: str,
    dependencies: _Dependencies,
    audit: InMemoryAuditTrail,
) -> None:
    service = UserTransferService(
        PostgresTransferRepository(factory),
        PostgresUserDirectory(factory),
        dependencies,
        dependencies,
        dependencies,
        audit,
        dependencies,
        property_managers=dependencies,
        names=dependencies,
        env="test",
    )
    service.transfer(
        Principal((GrantedPermission(USERS_TRANSFER),), user_id="admin-1"),
        "recep",
        TransferRequest(property_id, ORIGIN.sector_id, ORIGIN.job_title_id, None, expected_link=ORIGIN),
        "token-1",
        "corr-1",
    )


@pytest.fixture
def with_admin(factory: sessionmaker[Session]) -> sessionmaker[Session]:
    with factory.begin() as session:
        session.add(UserModel(id="admin-1", email="admin-1@exemplo.com", status="active"))
        session.flush()
        session.add(UserRoleModel(user_id="admin-1", role_code="admin"))

    return factory


def _assert_only_first_transfer(
    factory: sessionmaker[Session], audit: InMemoryAuditTrail, second: _Dependencies
) -> None:
    """`recep` ficou na property-2, com um so vinculo no historico e um so evento."""

    link, _, history = _state(factory)
    assert link == ("property-2", "sector-reception", "jt-recep")
    assert [item.property_id for item in history] == ["property-1"]
    assert [(event.success, event.metadata["officialLink"]["propertyId"]) for event in audit.events] == [
        (True, "property-2")
    ]
    assert (second.invalidations, second.applied) == (0, 0)


def test_VinculoEsperadoDesatualizadoERecusado(with_admin: sessionmaker[Session]) -> None:
    audit, second = InMemoryAuditTrail(), _Dependencies()
    _transfer_to(with_admin, "property-2", _Dependencies(), audit)

    with pytest.raises(UserLinkChangedError):
        _transfer_to(with_admin, "property-3", second, audit)

    _assert_only_first_transfer(with_admin, audit, second)


def test_VinculoTrocadoEntreALeituraEAGravacaoNaoEMovido(with_admin: sessionmaker[Session]) -> None:
    audit = InMemoryAuditTrail()
    # A primeira transferencia inteira cabe na consulta da segunda a Estrutura.
    second = _Dependencies(
        on_structure=lambda: _transfer_to(with_admin, "property-2", _Dependencies(), audit)
    )

    with pytest.raises(UserInvalidStateError):
        _transfer_to(with_admin, "property-3", second, audit)

    _assert_only_first_transfer(with_admin, audit, second)


def _wait_for_blocked_transfer(factory: sessionmaker[Session]) -> None:
    """Espera a segunda transferencia parar na trava do usuario, neste banco."""

    waiting = text(
        "SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' AND NOT granted "
        "AND database = (SELECT oid FROM pg_database WHERE datname = current_database())"
    )
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        with factory() as session:
            if session.scalar(waiting):
                return
        time.sleep(0.05)
    raise AssertionError("A segunda transferencia nao esperou a trava do usuario.")


def test_DuasTransferenciasSimultaneasComOMesmoVinculoEsperadoSoUmaVale(
    with_admin: sessionmaker[Session],
) -> None:
    audit = InMemoryAuditTrail()
    first_open, release = threading.Event(), threading.Event()
    errors: dict[str, Exception | None] = {}

    def hold_transaction() -> None:
        # O vinculo novo ja foi gravado, mas a transacao ainda nao foi confirmada.
        first_open.set()
        assert release.wait(WAIT_SECONDS)

    def run(name: str, property_id: str, dependencies: _Dependencies) -> None:
        try:
            _transfer_to(with_admin, property_id, dependencies, audit)
            errors[name] = None
        except Exception as error:  # noqa: BLE001 - o teste confere o tipo do erro.
            errors[name] = error

    second = _Dependencies()
    threads = [
        threading.Thread(
            target=run, args=("primeira", "property-2", _Dependencies(before_commit=hold_transaction))
        ),
        threading.Thread(target=run, args=("segunda", "property-3", second)),
    ]
    try:
        threads[0].start()
        assert first_open.wait(WAIT_SECONDS)
        # A segunda ainda le a property-1, igual ao vinculo esperado, e para na trava.
        threads[1].start()
        _wait_for_blocked_transfer(with_admin)
    finally:
        release.set()
        for thread in threads:
            if thread.ident is not None:
                thread.join(WAIT_SECONDS)

    assert errors["primeira"] is None
    assert isinstance(errors["segunda"], UserInvalidStateError)
    _assert_only_first_transfer(with_admin, audit, second)
