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
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError

from org_api.application.errors import (
    PreconditionFailedError,
    SectorHasLinkedUsersError,
    UnknownSectorsError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.sector_service import SectorService
from org_api.domain.permissions import SECTORS_UPDATE, GrantedPermission, Principal
from org_api.domain.property import PropertyType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
    PropertyTypeSectorLinkInspector,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


_ADMIN = Principal(user_id="admin", permissions=(GrantedPermission(SECTORS_UPDATE),))


class _ContadorDeLeituras:
    """Repositorio dos vinculos por tipo que conta as leituras dos tipos de um setor."""

    def __init__(self, repository: PostgresPropertyTypeSectorRepository) -> None:
        self._repository = repository
        self.leituras = 0

    def get(self, property_type):
        return self._repository.get(property_type)

    def replace(self, property_type, sector_ids, expected_version, history, before_commit=None):
        return self._repository.replace(
            property_type, sector_ids, expected_version, history, before_commit=before_commit
        )

    def types_of_sector(self, sector_id):
        self.leituras += 1
        return self._repository.types_of_sector(sector_id)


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
                    " (id, code, name, normalized_name, type, status, created_at, updated_at,"
                    " version)"
                    " values (:id, :code, :id, :id, 'operational', 'active', now(), now(), 1)"
                ),
                {"id": sector_id, "code": f"SET-{sector_id}"},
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

    replaced = repository.replace(PropertyType.HOTEL, ("b", "a"), expected_version=1, history=NO_HISTORY)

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
                expected_version=1, history=NO_HISTORY,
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
    repository.replace(PropertyType.HOTEL, ("recepcao",), expected_version=1, history=NO_HISTORY)

    with pytest.raises(IntegrityError), banco.begin() as connection:
        connection.execute(text("delete from sectors where id = 'recepcao'"))


def test_VerificacaoDaGravacaoRodaComOSetorBloqueadoENadaGravaQuandoRecusa(banco) -> None:
    """TASK-ORG-015: `before_commit` roda dentro da transacao, com a linha do setor bloqueada."""

    _cadastrar_setores(banco, "recepcao")
    sectors = PostgresSectorRepository(create_session_factory(banco))
    lido = sectors.get_by_id("recepcao")
    assert lido is not None

    def tentar_bloquear_para_vincular() -> None:
        # Mesmo bloqueio do vinculo por tipo (`_lock_active_sectors`), sem esperar.
        with pytest.raises(OperationalError), banco.begin() as connection:
            connection.execute(
                text("select id from sectors where id = 'recepcao' for share nowait")
            )
        raise SectorHasLinkedUsersError({"propertyTypes": ["hotel"]})

    with pytest.raises(SectorHasLinkedUsersError):
        sectors.inactivate(
            lido.inactivated(lido.updated_at),
            NO_HISTORY,
            before_commit=tentar_bloquear_para_vincular,
        )

    assert sectors.get_by_id("recepcao").is_active  # type: ignore[union-attr]


def test_InativacaoDeSetorVinculadoLeOsVinculosUmaVezNaGravacao(banco) -> None:
    """TASK-ORG-015: o servico nao confere antes; o 409 sai da conferencia na gravacao."""

    _cadastrar_setores(banco, "recepcao")
    session_factory = create_session_factory(banco)
    sectors = PostgresSectorRepository(session_factory)
    type_sectors = _ContadorDeLeituras(PostgresPropertyTypeSectorRepository(session_factory))
    type_sectors.replace(PropertyType.HEADQUARTERS, ("recepcao",), expected_version=1, history=NO_HISTORY)
    service = SectorService(
        repository=sectors,
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        link_inspector=PropertyTypeSectorLinkInspector(
            type_sectors, _SemVinculos(), PostgresSectorJobTitleRepository(session_factory)
        ),
        property_type_sectors=type_sectors,
        property_counter=PostgresPropertyRepository(session_factory),
        code_sequence=InMemoryCodeSequence(),
        collaborator_counter=_SemColaboradores(),
        cancellations=build_cancellations(),
    )

    with pytest.raises(SectorHasLinkedUsersError) as erro:
        service.inactivate(_ADMIN, "recepcao", expected_version=1)

    assert erro.value.details == {
        "propertyTypes": ["headquarters"],
        "effects": {"pendingInvitationsCount": 0, "removedJobTitlesCount": 0},
    }
    assert type_sectors.leituras == 1
    assert sectors.get_by_id("recepcao").is_active  # type: ignore[union-attr]


def test_VincularSetorInativoERecusadoNaGravacao(banco) -> None:
    """TASK-ORG-015: a gravacao confere de novo, com bloqueio, que o setor esta ativo."""

    _cadastrar_setores(banco, "recepcao")
    with banco.begin() as connection:
        connection.execute(text("update sectors set status = 'inactive' where id = 'recepcao'"))
    repository = PostgresPropertyTypeSectorRepository(create_session_factory(banco))

    with pytest.raises(UnknownSectorsError):
        repository.replace(PropertyType.HOTEL, ("recepcao",), expected_version=1, history=NO_HISTORY)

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


def test_ListByTypeLeTodasAsPropriedadesDoTipoNoPostgres(banco) -> None:
    """Base da retirada de setor do tipo (TASK-USER-012): inclui as inativas, so do tipo."""

    with banco.begin() as connection:
        for property_id, name, property_type, status in [
            ("p-b", "Hotel B", "hotel", "active"),
            ("p-a", "hotel a", "hotel", "inactive"),
            ("p-sede", "Sede", "headquarters", "active"),
        ]:
            connection.execute(
                text(
                    "insert into properties (id, code, name, normalized_name, document, type,"
                    " status, state_code, city, zip_code, address_line, created_at, updated_at,"
                    " version) values (:id, :id, :name, :name, :id, :type, :status, 'PR',"
                    " 'Curitiba', '80000100', 'Rua A, 1', now(), now(), 1)"
                ),
                {"id": property_id, "name": name, "type": property_type, "status": status},
            )
    repository = PostgresPropertyRepository(create_session_factory(banco))

    assert [p.property_id for p in repository.list_by_type(PropertyType.HOTEL)] == ["p-a", "p-b"]
    assert [p.property_id for p in repository.list_by_type(PropertyType.HEADQUARTERS)] == [
        "p-sede"
    ]


class _SemVinculos:
    """Contagem por setor do Servico de Usuarios, sempre zerada (SPEC-010)."""

    def count_sector(self, sector_id):  # type: ignore[no-untyped-def]
        del sector_id
        return StructureLinkCount(0, 0)


class _SemColaboradores:
    """Contagem de colaboradores por setor sem o Servico de Usuarios (TASK-ORG-026)."""

    def count_by_sector(self, sector_ids):  # type: ignore[no-untyped-def]
        return dict.fromkeys(sector_ids, 0)
