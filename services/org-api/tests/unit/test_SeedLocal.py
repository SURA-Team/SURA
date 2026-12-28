"""Carga inicial local do org-api, exercitada em SQLite em memoria (TASK-INFRA-019)."""

from __future__ import annotations

from datetime import UTC, datetime
from itertools import count

import pytest
from sqlalchemy import func, select
from sqlalchemy.pool import StaticPool

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import PropertyStatus, PropertyType
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.database.models import StructureHistoryEntryModel
from org_api.infrastructure.repositories import (
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)
from org_api.seed_local import (
    LOCAL_JOB_TITLES,
    LOCAL_PROPERTIES,
    LOCAL_SECTORS,
    CodeSequences,
    seed_local_structure,
)
from org_api.settings import OrgSettings

LOCAL = OrgSettings(sura_env="local")
NOW = datetime(2026, 10, 22, tzinfo=UTC)

# Identificadores usados nos vinculos oficiais de `users_api.seed_local`.
USERS_SEED_IDS = {
    "job_titles": {"job-title-receptionist", "job-title-cook"},
    "sectors": {"sector-reception", "sector-kitchen"},
    "properties": {"property-1", "property-2"},
}


@pytest.fixture
def factory():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    return create_session_factory(engine)


def _sequences() -> CodeSequences:
    property_numbers, sector_numbers, job_title_numbers = count(1), count(1), count(1)
    return CodeSequences(
        property=lambda: next(property_numbers),
        sector=lambda: next(sector_numbers),
        job_title=lambda: next(job_title_numbers),
    )


def _seed(factory, sequences: CodeSequences | None = None):
    return seed_local_structure(LOCAL, factory, sequences or _sequences(), NOW)


def test_usa_os_identificadores_da_carga_do_users_api():
    assert {job_title_id for job_title_id, _ in LOCAL_JOB_TITLES} == USERS_SEED_IDS["job_titles"]
    assert {sector_id for sector_id, _, _ in LOCAL_SECTORS} == USERS_SEED_IDS["sectors"]
    assert {local.property_id for local in LOCAL_PROPERTIES} == USERS_SEED_IDS["properties"]


def test_recusa_fora_do_ambiente_local(factory):
    with pytest.raises(RuntimeError):
        seed_local_structure(OrgSettings(sura_env="development"), factory, _sequences(), NOW)


def test_cria_cargos_setores_propriedades_e_vinculos(factory):
    result = _seed(factory)

    assert (result.job_titles, result.sectors, result.properties, result.links) == (2, 2, 2, 4)
    assert result.warnings == []

    job_title = PostgresJobTitleRepository(factory).get_by_id("job-title-receptionist")
    assert job_title is not None and job_title.is_active
    assert job_title.code == "CAR-0001"

    sector = PostgresSectorRepository(factory).get_by_id("sector-kitchen")
    assert sector is not None and sector.is_active

    prop = PostgresPropertyRepository(factory).get_by_id("property-1")
    assert prop is not None
    assert prop.data.type is PropertyType.HOTEL
    assert prop.status is PropertyStatus.ACTIVE

    hotel = PostgresPropertyTypeSectorRepository(factory).get(PropertyType.HOTEL)
    assert hotel.sector_ids == ("sector-reception", "sector-kitchen")

    sector_job_titles = PostgresSectorJobTitleRepository(factory)
    assert sector_job_titles.get("sector-reception").job_title_ids == ("job-title-receptionist",)
    assert sector_job_titles.get("sector-kitchen").job_title_ids == ("job-title-cook",)


def test_repetir_nao_duplica_nem_muda_versoes(factory):
    _seed(factory)
    hotel_version = PostgresPropertyTypeSectorRepository(factory).get(PropertyType.HOTEL).version

    result = _seed(factory)

    assert (result.job_titles, result.sectors, result.properties, result.links) == (0, 0, 0, 0)
    assert PostgresPropertyTypeSectorRepository(factory).get(PropertyType.HOTEL).version == (
        hotel_version
    )


def test_preserva_vinculos_existentes_e_acrescenta_os_que_faltam(factory):
    sectors = PostgresSectorRepository(factory)
    sectors.save(Sector.new("sector-own", "Governança", SectorType.SUPPORT, NOW, code="SET-0900"), NO_HISTORY)
    PostgresPropertyTypeSectorRepository(factory).replace(PropertyType.HOTEL, ("sector-own",), 1, NO_HISTORY)

    _seed(factory)

    hotel = PostgresPropertyTypeSectorRepository(factory).get(PropertyType.HOTEL)
    assert hotel.sector_ids == ("sector-own", "sector-reception", "sector-kitchen")


def test_nome_ja_usado_vira_aviso_e_nao_derruba_a_carga(factory):
    _, name = LOCAL_JOB_TITLES[0]
    PostgresJobTitleRepository(factory).save(
        JobTitle.new("job-title-own", "CAR-0900", JobTitleData(name=name), NOW), NO_HISTORY
    )

    result = _seed(factory)

    assert PostgresJobTitleRepository(factory).get_by_id("job-title-receptionist") is None
    assert result.job_titles == 1
    assert result.properties == 2
    assert any("job-title-receptionist" in warning for warning in result.warnings)


def test_a_carga_nao_grava_item_no_historico(factory):
    # SPEC-012, T027: so as operacoes feitas pela API tem autor para mostrar.
    _seed(factory)

    with factory() as session:
        assert session.scalar(select(func.count()).select_from(StructureHistoryEntryModel)) == 0


def test_codigo_ja_usado_avisa_e_segue_com_os_demais(factory):
    PostgresJobTitleRepository(factory).save(
        JobTitle.new("outro-cargo", "CAR-0001", JobTitleData(name="Outro cargo"), NOW), NO_HISTORY
    )
    PostgresSectorRepository(factory).save(
        Sector.new("outro-setor", "Outro setor", SectorType.SUPPORT, NOW, code="SET-0001"),
        NO_HISTORY,
    )

    result = _seed(factory)

    assert (result.job_titles, result.sectors) == (1, 1)
    assert any("nome ou código já usado" in warning for warning in result.warnings)
