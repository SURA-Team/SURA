"""Vinculo atomico de setores por tipo contra um PostgreSQL de verdade (TASK-ORG-002, ADR-017).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from org_api.application.errors import (
    PreconditionFailedError,
    SectorHasLinkedUsersError,
    UnknownSectorsError,
)
from org_api.domain.property import PropertyType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresPropertyTypeSectorRepository,
    PostgresSectorRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _cadastrar_setores(engine, *sector_ids: str) -> None:
    """Grava setores direto na tabela: o vinculo exige que o setor exista (TASK-ORG-015)."""

    with engine.begin() as connection:
        for sector_id in sector_ids:
            connection.execute(
                text(
                    "insert into sectors"
                    " (id, name, normalized_name, type, status, created_at, updated_at, version)"
                    " values (:id, :id, :id, 'operational', 'active', now(), now(), 1)"
                ),
                {"id": sector_id},
            )


def test_MigrationCriaUmaLinhaDeVersaoUmParaCadaTipo(banco) -> None:
    with banco.connect() as connection:
        rows = connection.execute(
            text("select property_type, version from property_type_sector_versions order by 1")
        ).all()

    assert [tuple(row) for row in rows] == [("headquarters", 1), ("hotel", 1)]


def test_SubstituirGravaESobeAVersaoNoBanco(banco) -> None:
    _cadastrar_setores(banco, "a", "b")
    repository = PostgresPropertyTypeSectorRepository(create_session_factory(banco))

    replaced = repository.replace(PropertyType.HOTEL, ("b", "a"), expected_version=1)

    assert (replaced.sector_ids, replaced.version) == (("b", "a"), 2)
    assert repository.get(PropertyType.HOTEL) == replaced
    assert repository.get(PropertyType.HEADQUARTERS).version == 1


def test_OitoSubstituicoesSimultaneasDaMesmaVersaoSoUmaPassaENadaFicaMisturado(banco) -> None:
    _cadastrar_setores(banco, *(f"s{number}{suffix}" for number in range(8) for suffix in "abc"))
    repository = PostgresPropertyTypeSectorRepository(create_session_factory(banco))
    barrier = Barrier(8)

    def write(number: int) -> str:
        barrier.wait()
        try:
            repository.replace(
                PropertyType.HOTEL,
                (f"s{number}a", f"s{number}b", f"s{number}c"),
                expected_version=1,
            )
        except PreconditionFailedError:
            return "412"
        return "ok"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(write, range(8)))

    stored = repository.get(PropertyType.HOTEL)
    assert results.count("ok") == 1
    assert results.count("412") == 7
    assert stored.version == 2
    # O estado final e a lista inteira de uma so requisicao, nunca uma mistura.
    prefixes = {sector_id[:-1] for sector_id in stored.sector_ids}
    assert len(stored.sector_ids) == 3
    assert len(prefixes) == 1


def test_BancoRecusaVinculoComSetorQueNaoExiste(banco) -> None:
    """TASK-ORG-015: a chave estrangeira impede vinculo com setor fora de `sectors`."""

    with pytest.raises(IntegrityError), banco.begin() as connection:
        connection.execute(
            text(
                "insert into property_type_sectors (property_type, sector_id, position)"
                " values ('hotel', 'setor-inexistente', 0)"
            )
        )


def test_VinculoTemIndicePorSetor(banco) -> None:
    """As consultas so por `sector_id` usam indice proprio (TASK-ORG-015)."""

    indexes = {
        index["name"]: index["column_names"]
        for index in inspect(banco).get_indexes("property_type_sectors")
    }

    assert indexes["ix_property_type_sectors_sector_id"] == ["sector_id"]


def test_SetorVinculadoNaoPodeSerApagadoDoBanco(banco) -> None:
    _cadastrar_setores(banco, "recepcao")
    repository = PostgresPropertyTypeSectorRepository(create_session_factory(banco))
    repository.replace(PropertyType.HOTEL, ("recepcao",), expected_version=1)

    with pytest.raises(IntegrityError), banco.begin() as connection:
        connection.execute(text("delete from sectors where id = 'recepcao'"))


def test_GravarInativacaoDeSetorVinculadoERecusadaNaMesmaTransacao(banco) -> None:
    """TASK-ORG-015: mesmo que o servico tenha lido antes do vinculo, a gravacao recusa."""

    _cadastrar_setores(banco, "recepcao")
    session_factory = create_session_factory(banco)
    sectors = PostgresSectorRepository(session_factory)
    lido = sectors.get_by_id("recepcao")
    PostgresPropertyTypeSectorRepository(session_factory).replace(
        PropertyType.HEADQUARTERS, ("recepcao",), expected_version=1
    )

    with pytest.raises(SectorHasLinkedUsersError) as erro:
        sectors.save(lido.inactivated(lido.updated_at))  # type: ignore[union-attr]

    assert erro.value.details == {"propertyTypes": ["headquarters"]}
    assert sectors.get_by_id("recepcao").is_active  # type: ignore[union-attr]


def test_VincularSetorInativoERecusadoNaGravacao(banco) -> None:
    """TASK-ORG-015: a gravacao confere de novo, com bloqueio, que o setor esta ativo."""

    _cadastrar_setores(banco, "recepcao")
    with banco.begin() as connection:
        connection.execute(text("update sectors set status = 'inactive' where id = 'recepcao'"))
    repository = PostgresPropertyTypeSectorRepository(create_session_factory(banco))

    with pytest.raises(UnknownSectorsError):
        repository.replace(PropertyType.HOTEL, ("recepcao",), expected_version=1)

    assert repository.get(PropertyType.HOTEL).sector_ids == ()


def test_DowngradeRemoveAsDuasTabelas(banco) -> None:
    command.downgrade(_alembic(), "base")

    with banco.connect() as connection:
        tables = connection.scalar(
            text(
                "select count(*) from information_schema.tables where table_name in"
                " ('property_type_sectors', 'property_type_sector_versions')"
            )
        )

    assert tables == 0
    command.upgrade(_alembic(), "head")
