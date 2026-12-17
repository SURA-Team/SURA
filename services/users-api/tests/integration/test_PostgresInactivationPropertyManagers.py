"""Inativacao com os responsaveis de propriedade contra um PostgreSQL de verdade (SPEC-013).

Caso "Inativacao com `apply` sem resposta: 503; a nova chamada retoma com o mesmo
`inactivationId`" da tabela de casos de teste (pesquisa D5, ADR-040). O org-api e a Auth API
sao dubles; o repositorio e o banco sao os reais, criados pelas migrations do Alembic.

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    AdminMinimumError,
    UserAlreadyInactiveError,
    UserNotFoundError,
)
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PropertyManagersUnavailableError,
)
from users_api.application.user_inactivation_service import UserInactivationService
from users_api.domain.permissions import USERS_INACTIVATE, GrantedPermission, Principal
from users_api.domain.property_managers import PropertyManagerChangeResult
from users_api.domain.transfer import Requester
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    UserInactivationModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_inactivation_repository import (
    PostgresInactivationRepository,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
PRINCIPAL = Principal((GrantedPermission(USERS_INACTIVATE),), user_id="gestor-1")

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
                UserModel(id="b", email="b@exemplo.com", status="active", first_name="Bruno", last_name="B"),
                UserModel(id="inativo", email="i@exemplo.com", status="inactive"),
                UserModel(id="a1", email="a1@exemplo.com", status="active"),
                UserModel(id="a2", email="a2@exemplo.com", status="active"),
            ]
        )
        session.flush()
        # O `admin` vem da migration.
        session.add_all(UserRoleModel(user_id=user_id, role_code="admin") for user_id in ("a1", "a2"))

    try:
        yield factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


class NoChat:
    """Chat de mentira: o aviso de `syncChatMember` (SPEC-022) nao e o assunto aqui."""

    def sync(self, state, correlation_id: str | None) -> None:
        pass


@dataclass
class Doubles:
    """Org-api e Auth API: as respostas sao roteirizadas, e as chamadas ficam registradas."""

    calls: list[tuple[str, str | None]] = field(default_factory=list)
    check_errors: list[Exception] = field(default_factory=list)
    apply_errors: list[Exception] = field(default_factory=list)

    def check(self, change, correlation_id) -> PropertyManagerChangeResult:
        self.calls.append(("check", None))
        if self.check_errors:
            raise self.check_errors.pop(0)
        return PropertyManagerChangeResult()

    def apply(self, operation_id, change, correlation_id) -> PropertyManagerChangeResult:
        self.calls.append(("apply", operation_id))
        if self.apply_errors:
            raise self.apply_errors.pop(0)
        return PropertyManagerChangeResult()

    def revoke_all(self, user_id, idempotency_key, correlation_id) -> None:
        self.calls.append(("revoke", idempotency_key))


class _AdminRequester:
    """Quem inativa tem o `admin`: as travas do ADR-030 tem teste de contrato proprio."""

    def subject(self, user_id: str):
        return None

    def requester(self, user_id: str | None) -> Requester:
        return Requester(None, True)

    def ancestors(self, job_title_id: str, access_token: str, correlation_id: str | None):
        return ()


def _service(factory: sessionmaker[Session], doubles: Doubles) -> UserInactivationService:
    return UserInactivationService(
        PostgresInactivationRepository(factory),
        doubles,
        InMemoryAuditTrail(),
        NoChat(),
        clock=lambda: NOW,
        property_managers=doubles,
        names=PostgresUserRepository(factory),
        transfers=_AdminRequester(),
        hierarchy=_AdminRequester(),
    )


def _state(factory: sessionmaker[Session], user_id: str) -> tuple[str, list[UserInactivationModel]]:
    with factory() as session:
        status = session.get(UserModel, user_id).status
        inactivations = list(
            session.scalars(select(UserInactivationModel).where(UserInactivationModel.user_id == user_id))
        )
        return status, inactivations


def test_ApplySemRespostaDeixaPendenteEARetomadaUsaOMesmoInactivationId(factory) -> None:
    doubles = Doubles(apply_errors=[PropertyManagersUnavailableError()])
    service = _service(factory, doubles)

    with pytest.raises(PropertyManagersUnavailableError):
        service.inactivate(PRINCIPAL, "b", "Desligamento", "corr-1")

    status, [pending] = _state(factory, "b")
    assert status == "inactive"
    assert pending.revoked_at is None
    assert ("revoke", pending.id) not in doubles.calls

    user = service.inactivate(PRINCIPAL, "b", "Desligamento", "corr-2")

    status, [done] = _state(factory, "b")
    assert user.resumed and done.id == pending.id
    assert done.revoked_at is not None
    assert doubles.calls == [
        ("check", None),
        ("apply", pending.id),
        ("apply", pending.id),
        ("revoke", pending.id),
    ]


def test_Cenario5_1_UltimoResponsavelNaoAlteraASituacao(factory) -> None:
    doubles = Doubles(check_errors=[LastPropertyManagerError(("property-1",))])

    with pytest.raises(LastPropertyManagerError):
        _service(factory, doubles).inactivate(PRINCIPAL, "b", "Desligamento", "corr-1")

    assert _state(factory, "b") == ("active", [])
    assert doubles.calls == [("check", None)]


@pytest.mark.parametrize(
    ("user_id", "error"),
    [("ninguem", UserNotFoundError), ("inativo", UserAlreadyInactiveError), ("a1", AdminMinimumError)],
    ids=["inexistente", "ja-inativo", "minimo-de-admin"],
)
def test_RecusasLocaisDoCheckDoRepositorioNaoAlteramNada(factory, user_id: str, error: type) -> None:
    repository = PostgresInactivationRepository(factory)

    with pytest.raises(error):
        repository.check(user_id)

    if user_id != "ninguem":
        status, inactivations = _state(factory, user_id)
        assert inactivations == []
        assert status in {"active", "inactive"}


def test_CheckDoRepositorioIndicaAInativacaoPendente(factory) -> None:
    repository = PostgresInactivationRepository(factory)

    assert repository.check("b") is False
    repository.start("b", "Desligamento", NOW)
    assert repository.check("b") is True
