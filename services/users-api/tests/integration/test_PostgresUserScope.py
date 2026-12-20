"""Alcance do escopo contra um PostgreSQL de verdade (SPEC-020, US1, cenario 5).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes de contrato.
Conferem que a condicao de alcance vale igual na pagina e no `COUNT` (SC-002) e que o
inativo, que guarda os ids do vinculo, fica fora de qualquer escopo (FR-009).
"""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.scope import Reach, reach_of
from users_api.domain.user import UserStatus
from users_api.domain.user_query import (
    OfficialLinkIds,
    UserSearch,
    UserStatusFilter,
    statuses_of,
)
from users_api.infrastructure.database import (
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from scope_support import seed_scope_users

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
REQUESTER = OfficialLinkIds("property-1", "sector-reception", "jt-recepcionista")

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
    factory = create_session_factory(create_database_engine(POSTGRES_URL or ""))
    seed_scope_users(factory)
    yield factory
    command.downgrade(_alembic(), "base")


def _reach(*scopes: str) -> Reach:
    reach = reach_of(set(scopes), REQUESTER)
    assert reach is not None
    return reach


@pytest.mark.parametrize(
    "reach, expected",
    [
        (Reach.everything(), {"user-p1-recepcao", "user-p1-cozinha", "user-p2-recepcao"}),
        (_reach("property"), {"user-p1-recepcao", "user-p1-cozinha"}),
        (_reach("sector"), {"user-p1-recepcao"}),
        (_reach("property", "sector"), {"user-p1-recepcao", "user-p1-cozinha"}),
    ],
)
def test_PaginaETotalUsamOMesmoAlcance(
    factory: sessionmaker[Session], reach: Reach, expected: set[str]
) -> None:
    directory = PostgresUserDirectory(factory)

    first = directory.list(UserSearch(reach=reach), offset=0, limit=1)
    everything = directory.list(UserSearch(reach=reach), offset=0, limit=50)

    assert {item.user_id for item in everything.items} == expected
    assert first.total_items == everything.total_items == len(expected)
    assert len(first.items) == 1


@pytest.mark.parametrize("reach", [_reach("property"), _reach("sector")])
def test_InativoFicaForaDeQualquerEscopo(factory: sessionmaker[Session], reach: Reach) -> None:
    page = PostgresUserDirectory(factory).list(
        UserSearch(statuses=frozenset({UserStatus.INACTIVE}), reach=reach), offset=0, limit=50
    )

    assert page.items == ()
    assert page.total_items == 0


@pytest.mark.parametrize(
    "reach, expected",
    [
        (Reach.everything(), {"conv-p1", "conv-p1-expirado", "conv-p2"}),
        (_reach("property"), {"conv-p1", "conv-p1-expirado"}),
        (_reach("sector"), {"conv-p1"}),
    ],
)
def test_ConvitePendenteEBuscaPorEmailRespeitamOAlcance(
    factory: sessionmaker[Session], reach: Reach, expected: set[str]
) -> None:
    # SPEC-015, cenario 1.6 e SC-004.
    guests = [
        ("conv-p1", "invited", "property-1", "sector-reception"),
        ("conv-p1-expirado", "invitation_expired", "property-1", "sector-kitchen"),
        ("conv-p2", "invited", "property-2", "sector-reception"),
    ]
    with factory.begin() as session:
        for user_id, status, _, _ in guests:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    invitation_sent_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
                )
            )
        session.flush()
        for user_id, _, property_id, sector_id in guests:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id="jt-recepcionista",
                )
            )
    directory = PostgresUserDirectory(factory)
    pending = UserSearch(statuses=statuses_of(UserStatusFilter.PENDING_INVITATION), reach=reach)
    by_email = UserSearch(text="conv-p", search_email=True, reach=reach)

    for search in (pending, by_email):
        first = directory.list(search, offset=0, limit=1)
        everything = directory.list(search, offset=0, limit=50)

        assert {item.user_id for item in everything.items} == expected
        assert first.total_items == everything.total_items == len(expected)


def test_FiltroForaDoAlcanceDevolveVazio(factory: sessionmaker[Session]) -> None:
    page = PostgresUserDirectory(factory).list(
        UserSearch(property_id="property-2", reach=_reach("property")), offset=0, limit=50
    )

    assert (page.items, page.total_items) == ((), 0)


def test_VinculoDoInativoNaoEDevolvido(factory: sessionmaker[Session]) -> None:
    links = PostgresOfficialLinkRepository(factory)

    inactive = links.find("user-inativo")
    active = links.find("user-p1-recepcao")

    assert inactive is not None and inactive.link is None
    assert active is not None and active.link == REQUESTER
    assert links.find("nao-existe") is None
