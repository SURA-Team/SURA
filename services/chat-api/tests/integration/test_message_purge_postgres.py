"""Expurgo das mensagens aos 5 anos contra o PostgreSQL (SPEC-026, T050; cenarios 3.1 e 3.2).

Pesquisa R7 e ADR-059, itens 1 a 3 e 7: a mensagem de 61 meses some e a de 59 fica; a
conversa deixa de devolve-la na janela e na previa da lista; varios lotes; duas execucoes
ao mesmo tempo sem erro nem duplicidade; a extensao recebe os ids na transacao do lote, e
a falha dela desfaz o lote; a linha JSON nao identifica mensagens nem conversas. O anexo e
da SPEC-029: aqui, uma extensao de teste faz o papel dele.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Sequence
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import list_messages, seed_messages
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

from chat_api.application.message_purge import MessagePurge, PurgeReport
from chat_api.jobs import purge_expired_messages as job
from chat_api.settings import ChatSettings

pytestmark = requires_postgres

CONVERSATIONS = "/api/v1/chat/conversations"


def _age(engine: Engine, conversation_id: str, seqs: Sequence[int], months: int) -> None:
    """Muda o `created_at` das mensagens para `months` meses atras."""

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                UPDATE messages
                SET created_at = now() - make_interval(months => :months)
                WHERE conversation_id = CAST(:id AS uuid) AND seq = ANY(:seqs)
                """
            ),
            {"id": conversation_id, "seqs": list(seqs), "months": months},
        )


def _seqs_left(engine: Engine, conversation_id: str) -> list[int]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT seq FROM messages WHERE conversation_id = CAST(:id AS uuid) ORDER BY seq"
            ),
            {"id": conversation_id},
        ).scalars()
        return [int(seq) for seq in rows]


def _ids(engine: Engine, conversation_id: str) -> list[str]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT id FROM messages WHERE conversation_id = CAST(:id AS uuid)"),
            {"id": conversation_id},
        ).scalars()
        return [str(message_id) for message_id in rows]


def _purge(engine: Engine, batch_size: int = 500, extensions: Sequence[Any] = ()) -> MessagePurge:
    return MessagePurge(
        unit_of_work(engine), retention_months=60, batch_size=batch_size, extensions=extensions
    )


def _group_with_messages(chat_app: ChatTestApp, engine: Engine, count: int) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    conversation_id = create_group(engine, "u-1", "u-2")
    seed_messages(engine, conversation_id, "u-1", count)
    return conversation_id


def test_cenarios_3_1_e_3_2_a_de_61_meses_some_e_a_de_59_fica(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group_with_messages(chat_app, clean_engine, 3)
    _age(clean_engine, conversation_id, [1], months=61)
    _age(clean_engine, conversation_id, [2], months=59)
    # Conversa cuja unica mensagem passou do prazo: a previa da lista fica sem ela.
    only_old = create_group(clean_engine, "u-1", "u-2", name="Antiga")
    seed_messages(clean_engine, only_old, "u-1", 1)
    _age(clean_engine, only_old, [1], months=61)

    report = _purge(clean_engine).run()

    assert not report.failed
    assert (report.deleted, report.batches) == (2, 1)
    # Cenario 3.1.
    assert _seqs_left(clean_engine, conversation_id) == [2, 3]
    assert _seqs_left(clean_engine, only_old) == []

    # Cenario 3.2: a janela e a previa da lista nao devolvem a mensagem apagada.
    response = list_messages(chat_app, conversation_id, "u-2")
    assert response.status_code == 200, response.text
    assert [item["seq"] for item in response.json()["data"]["items"]] == [2, 3]
    old_window = list_messages(chat_app, only_old, "u-2")
    assert old_window.status_code == 200, old_window.text
    assert old_window.json()["data"]["items"] == []

    listed = chat_app.client.get(CONVERSATIONS, headers=token("u-2"))
    assert listed.status_code == 200, listed.text
    by_id = {item["id"]: item for item in listed.json()["data"]["items"]}
    assert by_id[conversation_id]["lastMessage"]["seq"] == 3
    assert "lastMessage" not in by_id[only_old]
    # O `last_seq` da conversa nao volta (pesquisa R7).
    assert by_id[only_old]["lastSeq"] == 1


def test_varios_lotes_ate_nao_sobrar_nenhuma(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group_with_messages(chat_app, clean_engine, 25)
    _age(clean_engine, conversation_id, range(1, 24), months=61)

    report = _purge(clean_engine, batch_size=5).run()

    assert not report.failed
    assert (report.deleted, report.batches) == (23, 5)
    assert _seqs_left(clean_engine, conversation_id) == [24, 25]
    # A segunda execucao nao acha mais nada.
    again = _purge(clean_engine, batch_size=5).run()
    assert (again.deleted, again.batches, again.failed) == (0, 0, False)


class _SlowExtension:
    """Segura cada lote um pouco, para as duas execucoes se sobreporem."""

    def __init__(self) -> None:
        self.seen: list[str] = []
        self._lock = threading.Lock()

    def before_delete(self, repos: Any, message_ids: Sequence[str]) -> None:
        with self._lock:
            self.seen.extend(message_ids)
        time.sleep(0.05)


def test_duas_execucoes_ao_mesmo_tempo_sem_erro_nem_duplicidade(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group_with_messages(chat_app, clean_engine, 60)
    _age(clean_engine, conversation_id, range(1, 61), months=61)
    extension = _SlowExtension()
    reports: list[PurgeReport] = []
    barrier = threading.Barrier(2)

    def run() -> None:
        barrier.wait()
        reports.append(_purge(clean_engine, batch_size=5, extensions=[extension]).run())

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)

    assert len(reports) == 2
    assert not any(report.failed for report in reports)
    assert sum(report.deleted for report in reports) == 60
    # `SKIP LOCKED`: nenhuma mensagem passou por dois lotes.
    assert len(extension.seen) == len(set(extension.seen)) == 60
    assert _seqs_left(clean_engine, conversation_id) == []


def test_extensao_recebe_os_ids_na_transacao_do_lote(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group_with_messages(chat_app, clean_engine, 3)
    _age(clean_engine, conversation_id, [1, 2, 3], months=61)
    expected = sorted(_ids(clean_engine, conversation_id))
    observed: dict[str, Any] = {}

    class Probe:
        def before_delete(self, repos: Any, message_ids: Sequence[str]) -> None:
            observed["ids"] = sorted(message_ids)
            # Antes do DELETE: as mensagens ainda existem na transacao do lote...
            observed["visible"] = all(repos.messages.get(item) for item in message_ids)
            # ...e estao travadas por ela: outra conexao nao consegue trava-las.
            with clean_engine.connect() as other:
                try:
                    other.execute(
                        text(
                            "SELECT id FROM messages WHERE id = ANY(CAST(:ids AS uuid[])) "
                            "FOR UPDATE NOWAIT"
                        ),
                        {"ids": list(message_ids)},
                    )
                    observed["locked"] = False
                except OperationalError:
                    observed["locked"] = True

    report = _purge(clean_engine, extensions=[Probe()]).run()

    assert not report.failed and report.deleted == 3
    assert observed == {"ids": expected, "visible": True, "locked": True}


def test_falha_da_extensao_desfaz_o_lote(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _group_with_messages(chat_app, clean_engine, 4)
    _age(clean_engine, conversation_id, [1, 2, 3, 4], months=61)

    class Failing:
        def before_delete(self, repos: Any, message_ids: Sequence[str]) -> None:
            raise RuntimeError("Servico de Arquivos fora do ar")

    report = _purge(clean_engine, batch_size=2, extensions=[Failing()]).run()

    assert report.failed and report.failure == "RuntimeError"
    assert (report.deleted, report.batches) == (0, 0)
    assert _seqs_left(clean_engine, conversation_id) == [1, 2, 3, 4]


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def test_linha_json_sem_identificador_de_mensagem_nem_de_conversa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group_with_messages(chat_app, clean_engine, 3)
    _age(clean_engine, conversation_id, [1, 2], months=61)
    message_ids = _ids(clean_engine, conversation_id)
    logger = logging.getLogger("test.integration.purge")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    capture = _Capture()
    logger.addHandler(capture)

    code = job.main(purge=_purge(clean_engine), logger=logger, load_settings=ChatSettings)

    assert code == 0
    [raw] = capture.lines
    line = json.loads(raw)
    assert line["eventType"] == "chat_message_purge_finished"
    assert (line["deleted"], line["batches"], line["retentionMonths"]) == (2, 1, 60)
    assert line["cutoff"] and "durationMs" in line
    assert conversation_id not in raw
    assert not any(message_id in raw for message_id in message_ids)


def test_corte_e_lido_no_banco(clean_engine: Engine) -> None:
    with unit_of_work(clean_engine)() as repos:
        cutoff = repos.messages.retention_cutoff(60)
    with clean_engine.connect() as connection:
        expected = connection.execute(
            text("SELECT now() - make_interval(months => 60)")
        ).scalar_one()
    assert abs((expected - cutoff).total_seconds()) < 60
