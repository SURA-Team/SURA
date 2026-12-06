"""Filtro por setor e busca por nome de `listPropertyUserLinks` contra um PostgreSQL de verdade
(SPEC-009, T005).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios, para
conferir tambem o indice `ix_user_official_links_property_sector` (T006).
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from users_api.application.user_link_queries import UserLinkQueries
from users_api.domain.permissions import LINKS_READ, GrantedPermission, Principal
from users_api.infrastructure.database import (
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

PRINCIPAL = Principal(permissions=(GrantedPermission(LINKS_READ),))
# (id, situacao, nome, sobrenome, propriedade, setor)
USERS = [
    ("u-1", "active", "Érica", "Ávila", "property-1", "sector-a"),
    ("u-2", "blocked", "Bruno", "Erickson", "property-1", "sector-a"),
    ("u-3", "registration_pending", None, None, "property-1", "sector-a"),
    ("u-4", "active", "Carla", "Dias", "property-1", "sector-b"),
    ("u-5", "inactive", "Erica", "Inativa", "property-1", "sector-a"),
    ("u-6", "invited", None, None, "property-1", "sector-a"),
    ("u-7", "active", "Erica", "Outra", "property-2", "sector-a"),
]


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def queries(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[UserLinkQueries, object]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    factory = create_session_factory(engine)
    with factory.begin() as session:
        for user_id, status, first, last, *_ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=first,
                    last_name=last,
                )
            )
        session.flush()
        for user_id, *_, property_id, sector_id in USERS:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id="job-title-a",
                )
            )
    try:
        yield (
            UserLinkQueries(
                PostgresUserLinkRepository(factory), PostgresOfficialLinkRepository(factory)
            ),
            engine,
        )
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def test_SetorRestringeAosColaboradoresDoParETotalBateComAContagem(queries) -> None:
    link_queries, _ = queries

    result = link_queries.list_links(PRINCIPAL, "property-1", 1, 20, sector_id="sector-a")
    counts = link_queries.count_sector_links(PRINCIPAL, ["sector-a"], ["property-1"])

    # Sem nome por ultimo; inativo, convidado e outra propriedade ficam de fora.
    assert [link.user_id for link in result.items] == ["u-2", "u-1", "u-3"]
    assert result.total_items == counts[0].linked_users_count == 3


def test_BuscaSemAcentoESemCaixaSoNoNomeDosColaboradores(queries) -> None:
    link_queries, _ = queries

    result = link_queries.list_links(PRINCIPAL, "property-1", 1, 20, search="ÉRIC")
    in_sector = link_queries.list_links(
        PRINCIPAL, "property-1", 1, 20, sector_id="sector-b", search="erica"
    )
    by_email = link_queries.list_links(PRINCIPAL, "property-1", 1, 20, search="exemplo")

    # "Érica Ávila" pelo nome sem acento e "Bruno Erickson" pelo sobrenome.
    assert [link.user_id for link in result.items] == ["u-2", "u-1"]
    assert result.total_items == 2
    assert in_sector.items == () and in_sector.total_items == 0
    assert by_email.items == () and by_email.total_items == 0


def test_MigracaoCriaOIndiceDePropriedadeESetor(queries) -> None:
    _, engine = queries

    indexes = {
        index["name"]: index["column_names"]
        for index in inspect(engine).get_indexes("user_official_links")
    }

    assert indexes["ix_user_official_links_property_sector"] == ["property_id", "sector_id"]


def test_ConsultaPorIdentificadorTrazSituacaoEVinculoDoSetor(queries) -> None:
    # `lookupUsersByIds` le usuario e vinculo numa consulta so (SPEC-009, D4).
    from users_api.infrastructure.postgres_user_lookup_repository import (
        PostgresUserLookupRepository,
    )

    _, engine = queries
    repository = PostgresUserLookupRepository(create_session_factory(engine))

    records = repository.find_by_ids(["u-1", "u-5", "u-6", "nao-existe"])

    assert set(records) == {"u-1", "u-5", "u-6"}
    assert records["u-1"].is_sector_collaborator("property-1", "sector-a") is True
    assert records["u-1"].name == "Érica Ávila"
    # Inativo no par e convidado sem situacao de colaborador.
    assert records["u-5"].is_sector_collaborator("property-1", "sector-a") is False
    assert records["u-6"].is_sector_collaborator("property-1", "sector-a") is False
