from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest

from org_api.api import dependencies
from org_api.application.history_recorder import NO_HISTORY
from org_api.infrastructure.audit import StructuredLogAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryPropertyRepository,
    InMemorySectorRepository,
    PostgresPropertyRepository,
    PostgresSectorRepository,
    RepositorySectorCatalog,
)
from org_api.settings import load_org_settings


@pytest.fixture(autouse=True)
def _limpar_caches() -> Iterator[None]:
    dependencies.get_session_factory.cache_clear()
    yield
    dependencies.get_session_factory.cache_clear()


def test_BackendMemoryUsaRepositoriosEmMemoria() -> None:
    settings = load_org_settings({})

    assert isinstance(dependencies.build_property_repository(settings), InMemoryPropertyRepository)
    assert isinstance(dependencies.build_sector_repository(settings), InMemorySectorRepository)


def test_BackendPostgresUsaRepositoriosPostgres(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_org_settings(
        {"ORG_REPOSITORY_BACKEND": "postgres", "DATABASE_URL": "sqlite+pysqlite:///:memory:"}
    )
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)

    assert isinstance(dependencies.build_property_repository(settings), PostgresPropertyRepository)
    assert isinstance(dependencies.build_sector_repository(settings), PostgresSectorRepository)


def test_AuditoriaUsaLogEstruturadoEmQualquerBackend(monkeypatch: pytest.MonkeyPatch) -> None:
    dependencies.get_audit_trail.cache_clear()
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: load_org_settings({}))

    try:
        assert isinstance(dependencies.get_audit_trail(), StructuredLogAuditTrail)
    finally:
        dependencies.get_audit_trail.cache_clear()


@pytest.mark.parametrize(
    ("authorization", "expected"),
    [
        (None, None),
        ("", None),
        ("Basic abc", None),
        ("Bearer ", None),
        ("Bearer token-1", "token-1"),
        ("bearer   token-2 ", "token-2"),
    ],
)
def test_ExtractBearerToken(authorization: str | None, expected: str | None) -> None:
    assert dependencies._extract_bearer_token(authorization) == expected


def test_CorrelationIdValidoEMantido() -> None:
    assert dependencies.get_correlation_id("corr-123_abc.1:2") == "corr-123_abc.1:2"


@pytest.mark.parametrize("received", ["a" * 129, "valor com espaco", "<script>", "ção"])
def test_CorrelationIdInvalidoESubstituidoPorUmNovo(received: str) -> None:
    generated = dependencies.get_correlation_id(received)

    assert generated != received
    assert len(generated) <= dependencies.CORRELATION_ID_MAX_LENGTH


def test_CorrelationIdAusenteGeraUmNovo() -> None:
    assert dependencies.get_correlation_id(None)


def test_BackendMemoryUsaRepositorioDeSetoresPorTipoEmMemoria() -> None:
    from org_api.infrastructure.repositories import InMemoryPropertyTypeSectorRepository

    settings = load_org_settings({})

    assert isinstance(
        dependencies.build_property_type_sector_repository(settings),
        InMemoryPropertyTypeSectorRepository,
    )


def test_BackendMemoryLigaOVinculoPorTipoAoCadastroDeSetores() -> None:
    """TASK-ORG-015: em memoria, o vinculo por tipo confere os setores sob a mesma trava."""

    from datetime import UTC, datetime

    from org_api.application.errors import UnknownSectorsError
    from org_api.domain.property import PropertyType
    from org_api.domain.sector import Sector, SectorType

    now = datetime(2026, 10, 21, tzinfo=UTC)
    inativo = Sector.new("inativo", "Recepção", SectorType.OPERATIONAL, now, code="SET-inativo").inactivated(now)
    repository = dependencies.build_property_type_sector_repository(
        load_org_settings({}), InMemorySectorRepository([inativo])
    )

    with pytest.raises(UnknownSectorsError):
        repository.replace(PropertyType.HOTEL, ("inativo",), expected_version=1, history=NO_HISTORY)


def test_BackendMemoryLigaACargosDoSetorAoCadastroDeSetores() -> None:
    """TASK-ORG-010: em memoria, a lista de cargos confere o setor sob a mesma trava."""

    from datetime import UTC, datetime

    from org_api.domain.sector import Sector, SectorAlreadyInactiveError, SectorType
    from org_api.infrastructure.repositories import InMemoryJobTitleRepository

    now = datetime(2026, 10, 21, tzinfo=UTC)
    inativo = Sector.new("inativo", "Recepção", SectorType.OPERATIONAL, now, code="SET-inativo").inactivated(now)
    repository = dependencies.build_sector_job_title_repository(
        load_org_settings({}), InMemorySectorRepository([inativo]), InMemoryJobTitleRepository()
    )

    with pytest.raises(SectorAlreadyInactiveError):
        repository.replace("inativo", (), expected_version=1, history=NO_HISTORY)


def test_BackendPostgresUsaRepositorioDeSetoresPorTipoDoPostgres(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from org_api.infrastructure.repositories import PostgresPropertyTypeSectorRepository

    settings = load_org_settings(
        {"ORG_REPOSITORY_BACKEND": "postgres", "DATABASE_URL": "sqlite+pysqlite:///:memory:"}
    )
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)

    assert isinstance(
        dependencies.build_property_type_sector_repository(settings),
        PostgresPropertyTypeSectorRepository,
    )


def test_CatalogoDeSetoresUsaOCadastroDeSetores() -> None:
    """TASK-ORG-015: o vinculo por tipo consulta os setores cadastrados."""

    catalog = dependencies.get_sector_catalog(InMemorySectorRepository())

    assert isinstance(catalog, RepositorySectorCatalog)
    assert catalog.find_by_ids(["qualquer"]) == {}


def test_ClienteDoServicoDeArquivosUsaTimeoutECircuitoConfigurados(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = load_org_settings(
        {
            "FILES_API_BASE_URL": "http://toxiproxy:8668",
            "FILES_API_TIMEOUT_SECONDS": "0.5",
            "FILES_API_CIRCUIT_FAILURE_THRESHOLD": "1",
        }
    )
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)
    dependencies.get_files_api_circuit_breaker.cache_clear()
    dependencies.get_files_api_client.cache_clear()

    try:
        client = dependencies.get_files_api_client()
    finally:
        dependencies.get_files_api_client.cache_clear()
        dependencies.get_files_api_circuit_breaker.cache_clear()

    http_client = client._client
    assert str(http_client.base_url) == "http://toxiproxy:8668"
    assert http_client.timeout == httpx.Timeout(0.5)
    assert client._circuit_breaker._failure_threshold == 1


def test_ClienteDosVinculosDaFotoUsaTimeoutEOCircuitoDoServicoDeArquivos(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`linkFile`/`unlinkFile` e `issueFileReadUrl` dividem o circuito (TASK-ORG-022)."""

    settings = load_org_settings(
        {
            "FILES_API_BASE_URL": "http://toxiproxy:8668",
            "FILES_API_TIMEOUT_SECONDS": "0.5",
            "FILES_API_MAX_RETRIES": "2",
            "FILES_API_CIRCUIT_FAILURE_THRESHOLD": "1",
        }
    )
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)
    dependencies.get_files_api_circuit_breaker.cache_clear()
    dependencies.get_files_api_client.cache_clear()
    dependencies.get_files_api_links_client.cache_clear()

    try:
        links_client = dependencies.get_files_api_links_client()
        read_client = dependencies.get_files_api_client()
    finally:
        dependencies.get_files_api_links_client.cache_clear()
        dependencies.get_files_api_client.cache_clear()
        dependencies.get_files_api_circuit_breaker.cache_clear()

    http_client = links_client._client
    assert str(http_client.base_url) == "http://toxiproxy:8668"
    assert http_client.timeout == httpx.Timeout(0.5)
    assert links_client._max_retries == 2
    assert links_client._circuit_breaker._failure_threshold == 1
    assert links_client._circuit_breaker is read_client._circuit_breaker


def test_ClienteDoVinculoOficialECompartilhadoPeloServico(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SPEC-020: o cliente de `getUserOfficialLink` e criado uma vez so, como os demais."""

    monkeypatch.setattr(dependencies, "get_org_settings", lambda: load_org_settings({}))
    dependencies.get_official_link_client.cache_clear()

    try:
        primeiro = dependencies.get_official_link_client()
        segundo = dependencies.get_official_link_client()
    finally:
        dependencies.get_official_link_client.cache_clear()

    assert primeiro is segundo


def test_BackendMemoryDivideOHistoricoEntreOsRepositorios() -> None:
    # SPEC-012, T027: uma operacao que muda varios registros grava num historico so.
    settings = load_org_settings({})
    history = dependencies.get_in_memory_history_repository()

    repositories = (
        dependencies.build_property_repository(settings),
        dependencies.build_sector_repository(settings),
        dependencies.build_job_title_repository(settings),
        dependencies.build_property_type_sector_repository(settings),
        dependencies.build_sector_job_title_repository(settings),
        dependencies.build_property_sector_manager_repository(settings),
    )

    assert all(repository.history is history for repository in repositories)
