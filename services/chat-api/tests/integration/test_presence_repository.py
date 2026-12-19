"""Repositorio da presenca no PostgreSQL (SPEC-027, T011; pesquisa R2 a R4; D5).

Gravacao e transicao, regravacao que refaz a tabela depois de esvaziada (autocorrecao),
carencia sem renovacao pelo batimento, varredura concorrente sem apagar duas vezes e
aviso so depois do commit. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import threading
import uuid

import psycopg
from chat_database import postgres_url, requires_postgres
from chat_realtime import add_active_member, unit_of_work
from sqlalchemy import Engine, text

from chat_api.domain.member import MemberStatus
from chat_api.infrastructure.realtime.postgres_notifier import libpq_dsn

pytestmark = requires_postgres

INSTANCE = str(uuid.uuid4())


def _id() -> str:
    return str(uuid.uuid4())


def _count(engine: Engine, where: str = "true") -> int:
    with engine.connect() as connection:
        return connection.execute(
            text(f"SELECT count(*) FROM chat_presence_connections WHERE {where}")
        ).scalar_one()


def test_abertura_diz_se_ja_havia_outra_linha_valida(clean_engine: Engine) -> None:
    first, second = _id(), _id()
    with unit_of_work(clean_engine)() as repos:
        assert repos.presence.open(first, "u-1", INSTANCE, 30) is False
    with unit_of_work(clean_engine)() as repos:
        assert repos.presence.open(second, "u-1", INSTANCE, 30) is True
    assert _count(clean_engine, "user_id = 'u-1' AND is_open") == 2


def test_tabela_e_unlogged(clean_engine: Engine) -> None:
    with clean_engine.connect() as connection:
        persistence = connection.execute(
            text(
                "SELECT relpersistence FROM pg_class WHERE relname = 'chat_presence_connections'"
            )
        ).scalar_one()
    assert persistence == "u"


def test_batimento_refaz_a_tabela_depois_de_esvaziada(clean_engine: Engine) -> None:
    connection_id = _id()
    with unit_of_work(clean_engine)() as repos:
        repos.presence.open(connection_id, "u-1", INSTANCE, 30)
    with clean_engine.begin() as connection:
        connection.execute(text("TRUNCATE chat_presence_connections"))
    with unit_of_work(clean_engine)() as repos:
        repos.presence.refresh_open([(connection_id, "u-1")], INSTANCE, 30)
    assert _count(clean_engine, "is_open AND expires_at > now()") == 1


def test_carencia_nao_e_renovada_pelo_batimento(clean_engine: Engine) -> None:
    connection_id = _id()
    with unit_of_work(clean_engine)() as repos:
        repos.presence.open(connection_id, "u-1", INSTANCE, 30)
    with unit_of_work(clean_engine)() as repos:
        repos.presence.start_grace(connection_id, "u-1", INSTANCE, 0)
        repos.presence.start_grace(connection_id, "u-1", INSTANCE, 0)  # idempotente
    with unit_of_work(clean_engine)() as repos:
        repos.presence.refresh_open([(connection_id, "u-1")], INSTANCE, 30)
    assert _count(clean_engine, "is_open") == 0
    with unit_of_work(clean_engine)() as repos:
        assert repos.presence.sweep(1000) == ["u-1"]
    assert _count(clean_engine) == 0


def test_fechamento_antes_do_batimento_nao_e_reaberto(clean_engine: Engine) -> None:
    # Corrida do CI: a inativacao apagou a linha, o fechamento correu, e so depois o
    # batimento, que leu a conexao antes, grava. A linha fica fechada.
    connection_id = _id()
    with unit_of_work(clean_engine)() as repos:
        repos.presence.start_grace(connection_id, "u-1", INSTANCE, 15)
    with unit_of_work(clean_engine)() as repos:
        repos.presence.refresh_open([(connection_id, "u-1")], INSTANCE, 30)
    assert _count(clean_engine, "is_open") == 0
    assert _count(clean_engine, "NOT is_open AND expires_at > now()") == 1


def test_varredura_nao_avisa_quem_ainda_tem_linha_valida(clean_engine: Engine) -> None:
    old, new = _id(), _id()
    with unit_of_work(clean_engine)() as repos:
        repos.presence.open(old, "u-1", INSTANCE, 30)
        repos.presence.open(new, "u-1", INSTANCE, 30)
        repos.presence.start_grace(old, "u-1", INSTANCE, 0)
    with unit_of_work(clean_engine)() as repos:
        assert repos.presence.sweep(1000) == []
    assert _count(clean_engine) == 1


def test_desligamento_ordenado_poe_as_linhas_da_instancia_em_carencia(
    clean_engine: Engine,
) -> None:
    other = str(uuid.uuid4())
    with unit_of_work(clean_engine)() as repos:
        repos.presence.open(_id(), "u-1", INSTANCE, 30)
        repos.presence.open(_id(), "u-2", other, 30)
        repos.presence.start_grace_for_instance(INSTANCE, 15)
    assert _count(clean_engine, "user_id = 'u-1' AND NOT is_open") == 1
    assert _count(clean_engine, "user_id = 'u-2' AND is_open") == 1


def test_leitura_com_chat_members(clean_engine: Engine) -> None:
    add_active_member(clean_engine, "u-1")
    add_active_member(clean_engine, "u-2")
    with unit_of_work(clean_engine)() as repos:
        repos.presence.open(_id(), "u-1", INSTANCE, 30)
    with unit_of_work(clean_engine)() as repos:
        facts = repos.presence.facts(["u-1", "u-2", "u-x"])
    assert facts["u-1"].member_status is MemberStatus.ACTIVE
    assert facts["u-1"].has_valid_connection is True
    assert facts["u-2"].has_valid_connection is False
    assert facts["u-x"].member_status is None


def test_varredura_concorrente_nao_apaga_duas_vezes(clean_engine: Engine) -> None:
    with unit_of_work(clean_engine)() as repos:
        for i in range(200):
            connection_id = _id()
            repos.presence.open(connection_id, f"u-{i}", INSTANCE, 30)
            repos.presence.start_grace(connection_id, f"u-{i}", INSTANCE, 0)

    results: list[list[str]] = []
    barrier = threading.Barrier(2)

    def sweep() -> None:
        barrier.wait()
        with unit_of_work(clean_engine)() as repos:
            results.append(repos.presence.sweep(1000))

    threads = [threading.Thread(target=sweep) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    swept = [user for result in results for user in result]
    assert sorted(swept) == sorted(f"u-{i}" for i in range(200))
    assert len(swept) == len(set(swept))


def test_aviso_so_depois_do_commit(clean_engine: Engine) -> None:
    with psycopg.connect(libpq_dsn(postgres_url()), autocommit=True) as listener:
        listener.execute("LISTEN chat_realtime")
        try:
            with unit_of_work(clean_engine)() as repos:
                repos.presence.open(_id(), "u-1", INSTANCE, 30)
                repos.notifier.notify_presence("u-1", "corr-1")
                raise RuntimeError("desfaz")
        except RuntimeError:
            pass
        assert list(listener.notifies(timeout=0.3)) == []
        with unit_of_work(clean_engine)() as repos:
            repos.notifier.notify_presence("u-1", "corr-2")
        notices = [n.payload for n in listener.notifies(timeout=1, stop_after=1)]
    assert notices == ['{"type":"presence","userId":"u-1","correlationId":"corr-2"}']
    assert _count(clean_engine) == 0
