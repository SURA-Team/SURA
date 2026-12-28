"""Responsaveis do setor na propriedade contra um PostgreSQL de verdade (SPEC-009, T013;
research D1, D2, D3 e D7).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier, Event, Thread

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from org_api.application.errors import PreconditionFailedError, SectorNotFoundError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import (
    Property,
    PropertyAlreadyInactiveError,
    PropertyData,
    PropertyStatus,
    PropertyType,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresPropertyRepository,
    PostgresPropertySectorManagerRepository,
    PostgresPropertyTypeSectorRepository,
)
from org_api.infrastructure.repositories import (
    postgres_property_sector_manager_repository as repository_module,
)
from org_api.infrastructure.repositories.postgres_property_sector_manager_repository import (
    end_sector_lists,
    removal_of_user,
    write_sector_lists,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 6, 15, 30, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


def _property(property_id: str, document: str) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=document,
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=(PropertyManagerAssignment("dono", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    properties = PostgresPropertyRepository(create_session_factory(engine))
    properties.save(_property("p-1", "11111111000111"), NO_HISTORY)
    properties.save(_property("p-2", "22222222000122"), NO_HISTORY)
    with engine.begin() as connection:
        for sector_id in ("s-1", "s-2", "s-3"):
            connection.execute(
                text(
                    "insert into sectors"
                    " (id, code, name, normalized_name, type, status, created_at, updated_at,"
                    " version)"
                    " values (:id, :code, :id, :id, 'operational', 'active', now(), now(), 1)"
                ),
                {"id": sector_id, "code": f"SET-{sector_id}"},
            )
        _put_in_hotel_type(connection, "s-1", "s-2", "s-3")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")

def _put_in_hotel_type(connection, *sector_ids: str) -> None:
    """Os setores no tipo `hotel`: a troca confere de novo o setor no tipo (item 3 do QA)."""

    connection.execute(
        text(
            "insert into property_type_sector_versions (property_type, version)"
            " values ('hotel', 1) on conflict do nothing"
        )
    )
    for position, sector_id in enumerate(sector_ids):
        connection.execute(
            text(
                "insert into property_type_sectors (property_type, sector_id, position)"
                " values ('hotel', :sector_id, :position)"
            ),
            {"sector_id": sector_id, "position": position},
        )


def _manager(user_id: str, primary: bool = False, position: int = 0) -> SectorManager:
    return SectorManager(user_id, primary, position, NOW, "admin")


def _repository(banco: Engine) -> PostgresPropertySectorManagerRepository:
    return PostgresPropertySectorManagerRepository(create_session_factory(banco))


def _roles(item) -> list[tuple[str, bool]]:
    return [(manager.user_id, manager.primary) for manager in item.managers]


def test_ParSemLinhaTemListaVaziaNaVersaoUm(banco) -> None:
    item = _repository(banco).get("p-1", "s-1")

    assert (item.managers, item.version) == ((), 1)


def test_TrocaComAVersaoCertaGravaESobeAVersao(banco) -> None:
    repository = _repository(banco)

    replaced = repository.replace(
        "p-1", "s-1", (_manager("u-2", position=1), _manager("u-1", True, 0)), expected_version=1, history=NO_HISTORY
    )

    assert replaced.version == 2
    assert repository.get("p-1", "s-1") == replaced
    assert _roles(replaced) == [("u-1", True), ("u-2", False)]
    # A data volta com o fuso, como foi gravada.
    assert repository.get("p-1", "s-1").managers[0].assigned_at == NOW


def test_TrocaComVersaoAntigaE412ENadaMuda(banco) -> None:
    repository = _repository(banco)
    first = repository.replace("p-1", "s-1", (_manager("u-1", True),), expected_version=1, history=NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.replace("p-1", "s-1", (_manager("u-9", True),), expected_version=1, history=NO_HISTORY)

    assert repository.get("p-1", "s-1") == first


@pytest.mark.parametrize("first_row_exists", [True, False], ids=["com-linha", "primeira-linha"])
def test_DuasTrocasSimultaneasSoUmaPassa(banco, first_row_exists: bool) -> None:
    repository = _repository(banco)
    expected = 1
    if first_row_exists:
        repository.replace("p-1", "s-1", (_manager("u-0", True),), expected_version=1, history=NO_HISTORY)
        expected = 2
    barrier = Barrier(2)

    def write(user_id: str) -> str:
        barrier.wait()
        try:
            repository.replace("p-1", "s-1", (_manager(user_id, True),), expected_version=expected, history=NO_HISTORY)
        except PreconditionFailedError:
            return "412"
        return "ok"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, ["u-a", "u-b"]))

    stored = repository.get("p-1", "s-1")
    assert sorted(results) == ["412", "ok"]
    assert stored.version == expected + 1
    assert len(stored.managers) == 1


def test_ListasDoUsuarioEDaPropriedade(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True), _manager("u-2", position=1)), 1, NO_HISTORY)
    repository.replace("p-1", "s-2", (_manager("u-2", True),), 1, NO_HISTORY)
    repository.replace("p-2", "s-1", (_manager("u-3", True),), 1, NO_HISTORY)
    repository.replace("p-2", "s-3", (), 1, NO_HISTORY)

    of_user = repository.lists_of_user("u-2")
    of_property = repository.lists_of_property("p-2")

    assert [(item.property_id, item.sector_id) for item in of_user] == [("p-1", "s-1"), ("p-1", "s-2")]
    # A lista vazia de p-2/s-3 nao conta.
    assert [(item.property_id, item.sector_id) for item in of_property] == [("p-2", "s-1")]


def test_RetiradaPorUsuarioAplicaOEncerramentoESobeAVersao(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True), _manager("u-2", position=1)), 1, NO_HISTORY)
    repository.replace("p-1", "s-2", (_manager("u-1", True),), 1, NO_HISTORY)
    factory = create_session_factory(banco)

    with factory.begin() as session:
        write_sector_lists(session, removal_of_user(repository.lists_of_user("u-1"), "u-1"))

    first, second = repository.get("p-1", "s-1"), repository.get("p-1", "s-2")
    assert (_roles(first), first.version) == ([("u-2", True)], 3)
    assert (second.managers, second.version) == ((), 3)


def test_RetiradaComVersaoMudadaNaoGravaNada(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
    stale = repository.lists_of_user("u-1")
    repository.replace("p-1", "s-1", (_manager("u-1", True), _manager("u-2", position=1)), 2, NO_HISTORY)
    factory = create_session_factory(banco)

    with pytest.raises(PreconditionFailedError), factory.begin() as session:
        write_sector_lists(session, removal_of_user(stale, "u-1"))

    assert repository.get("p-1", "s-1").version == 3


def test_EncerramentoPorPropriedadeEPorSetorDoTipo(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
    repository.replace("p-1", "s-2", (_manager("u-2", True),), 1, NO_HISTORY)
    repository.replace("p-2", "s-1", (_manager("u-3", True),), 1, NO_HISTORY)
    repository.replace("p-2", "s-2", (_manager("u-4", True),), 1, NO_HISTORY)
    factory = create_session_factory(banco)

    with factory.begin() as session:
        by_property = end_sector_lists(session, property_id="p-1")
    with factory.begin() as session:
        by_sector = end_sector_lists(session, sector_ids=["s-1"], property_type="hotel")

    assert [(item.property_id, item.sector_id, item.version) for item in by_property] == [
        ("p-1", "s-1", 3),
        ("p-1", "s-2", 3),
    ]
    assert [manager.user_id for item in by_property for manager in item.previous] == ["u-1", "u-2"]
    # p-1/s-1 ja estava vazia: so p-2/s-1 muda.
    assert [(item.property_id, item.sector_id) for item in by_sector] == [("p-2", "s-1")]
    assert repository.get("p-2", "s-2").managers != ()
    assert repository.get("p-2", "s-1").managers == ()


def test_EncerramentoSobeAVersaoDaListaJaVazia(banco) -> None:
    # Revisao do QA no #145, item 3: a troca que leu a versao antes da inativacao recusa
    # com 412, mesmo com a lista vazia, e nao grava na propriedade inativada.
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
    repository.replace("p-1", "s-1", (), 2, NO_HISTORY)
    factory = create_session_factory(banco)

    with factory.begin() as session:
        ended = end_sector_lists(session, property_id="p-1")

    assert ended == ()
    assert repository.get("p-1", "s-1").version == 4
    with pytest.raises(PreconditionFailedError):
        repository.replace("p-1", "s-1", (_manager("u-2", True),), 3, NO_HISTORY)


def test_TrocaNaPropriedadeJaInativaE409ENadaMuda(banco) -> None:
    with banco.begin() as connection:
        connection.execute(text("update properties set status = 'inactive' where id = 'p-1'"))

    with pytest.raises(PropertyAlreadyInactiveError):
        _repository(banco).replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)

    assert _repository(banco).get("p-1", "s-1").managers == ()


def test_TrocaComOSetorForaDoTipoE404ENadaMuda(banco) -> None:
    with banco.begin() as connection:
        connection.execute(text("delete from property_type_sectors where sector_id = 's-2'"))

    with pytest.raises(SectorNotFoundError):
        _repository(banco).replace("p-1", "s-2", (_manager("u-1", True),), 1, NO_HISTORY)

    assert _repository(banco).get("p-1", "s-2").managers == ()


def test_TrocaEsperaAInativacaoEmCursoERecusa(banco) -> None:
    # A inativacao trava a propriedade (`save_property`, FOR UPDATE) antes de encerrar as
    # listas. A troca da lista ainda sem versao espera o commit e ve a propriedade inativa.
    repository = _repository(banco)
    started, outcome = Event(), {}

    def replace() -> None:
        started.set()
        try:
            repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
            outcome["result"] = "ok"
        except PropertyAlreadyInactiveError:
            outcome["result"] = "409"

    with banco.begin() as connection:
        connection.execute(text("select id from properties where id = 'p-1' for update"))
        worker = Thread(target=replace)
        worker.start()
        started.wait()
        worker.join(timeout=1)
        assert worker.is_alive()  # parada na trava da propriedade
        connection.execute(text("update properties set status = 'inactive' where id = 'p-1'"))
    worker.join(timeout=10)

    assert outcome == {"result": "409"}
    assert repository.get("p-1", "s-1").managers == ()


def test_RetiradaDoTipoEsperaATrocaEmCursoEEncerraALista(
    banco, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A troca segura a versao dos setores do tipo (FOR SHARE) ate o commit; a retirada do
    # setor espera e, depois, encerra a lista gravada pela troca (D7).
    repository = _repository(banco)
    types = PostgresPropertyTypeSectorRepository(create_session_factory(banco))
    holding, release = Event(), Event()

    def slow_write(session, updated):  # type: ignore[no-untyped-def]
        previous = write_sector_lists(session, updated)
        holding.set()
        release.wait(10)

        return previous

    monkeypatch.setattr(repository_module, "write_sector_lists", slow_write)
    outcome: dict[str, tuple] = {}

    def remove_from_type() -> None:
        replacement = types.replace_with_ended_managers(PropertyType.HOTEL, ("s-2", "s-3"), 1, NO_HISTORY)
        outcome["ended"] = replacement.ended_sector_managers

    writer = Thread(target=repository.replace, args=("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY))
    writer.start()
    assert holding.wait(10)
    remover = Thread(target=remove_from_type)
    remover.start()
    remover.join(timeout=1)
    assert remover.is_alive()  # parada na versao do tipo, travada pela troca
    release.set()
    writer.join(timeout=10)
    remover.join(timeout=10)

    assert [(item.property_id, item.sector_id) for item in outcome["ended"]] == [("p-1", "s-1")]
    assert repository.get("p-1", "s-1").managers == ()


def test_BancoRecusaDoisPrincipaisNoMesmoPar(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)

    with pytest.raises(Exception), banco.begin() as connection:  # noqa: B017
        connection.execute(
            text(
                "insert into property_sector_managers"
                " (property_id, sector_id, user_id, is_primary, position, assigned_at, assigned_by)"
                " values ('p-1', 's-1', 'u-2', true, 1, now(), 'admin')"
            )
        )


def test_MigracaoCriaOsIndices(banco) -> None:
    indexes = {
        index["name"]: index["column_names"]
        for index in inspect(banco).get_indexes("property_sector_managers")
    }

    assert indexes["ix_property_sector_managers_user_id"] == ["user_id"]
    assert indexes["ux_property_sector_managers_primary"] == ["property_id", "sector_id"]


def test_QuemFicaMantemInicioEAutoriaGravados(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
    kept = repository.get("p-1", "s-1").managers[0]

    repository.replace(
        "p-1", "s-1", (kept, SectorManager("u-2", False, 1, LATER, "outro-admin")), 2, NO_HISTORY
    )

    stored = {manager.user_id: manager for manager in repository.get("p-1", "s-1").managers}
    assert (stored["u-1"].assigned_at, stored["u-1"].assigned_by) == (NOW, "admin")
    assert (stored["u-2"].assigned_at, stored["u-2"].assigned_by) == (LATER, "outro-admin")


# Efeitos na mesma transacao (SPEC-009, T041 e T042; research D7)


def test_InativacaoDaPropriedadeEncerraOsResponsaveisNaMesmaTransacao(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True), _manager("u-2", position=1)), 1, NO_HISTORY)
    repository.replace("p-1", "s-2", (_manager("u-3", True),), 1, NO_HISTORY)
    repository.replace("p-2", "s-1", (_manager("u-4", True),), 1, NO_HISTORY)
    properties = PostgresPropertyRepository(create_session_factory(banco))
    current = properties.get_by_id("p-1")
    assert current is not None

    ended = properties.inactivate(current.inactivate(updated_at=LATER), NO_HISTORY)

    assert [(item.property_id, item.sector_id, item.version) for item in ended] == [
        ("p-1", "s-1", 3),
        ("p-1", "s-2", 3),
    ]
    assert properties.get_by_id("p-1").is_inactive
    assert repository.get("p-1", "s-1").managers == ()
    # A outra propriedade nao muda.
    assert repository.get("p-2", "s-1").managers != ()


def test_InativacaoComVersaoAntigaNaoEncerraNada(banco) -> None:
    repository = _repository(banco)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
    properties = PostgresPropertyRepository(create_session_factory(banco))
    current = properties.get_by_id("p-1")
    assert current is not None
    properties.save(current.with_data(current.data, updated_at=LATER), NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        properties.inactivate(current.inactivate(updated_at=LATER), NO_HISTORY)

    assert repository.get("p-1", "s-1").managers != ()
    assert not properties.get_by_id("p-1").is_inactive


def test_RetiradaDoSetorDoTipoEncerraOsResponsaveisNasPropriedadesDoTipo(banco) -> None:
    repository = _repository(banco)
    type_sectors = PostgresPropertyTypeSectorRepository(create_session_factory(banco))
    type_sectors.replace(PropertyType.HOTEL, ("s-1", "s-2"), expected_version=1, history=NO_HISTORY)
    repository.replace("p-1", "s-1", (_manager("u-1", True),), 1, NO_HISTORY)
    repository.replace("p-2", "s-1", (_manager("u-2", True),), 1, NO_HISTORY)
    repository.replace("p-1", "s-2", (_manager("u-3", True),), 1, NO_HISTORY)

    replacement = type_sectors.replace_with_ended_managers(
        PropertyType.HOTEL, ("s-2",), expected_version=2, history=NO_HISTORY
    )

    assert replacement.sectors.sector_ids == ("s-2",)
    assert sorted((item.property_id, item.sector_id) for item in replacement.ended_sector_managers) == [
        ("p-1", "s-1"),
        ("p-2", "s-1"),
    ]
    assert repository.get("p-1", "s-1").managers == ()
    assert repository.get("p-2", "s-1").managers == ()
    assert [m.user_id for m in repository.get("p-1", "s-2").managers] == ["u-3"]
