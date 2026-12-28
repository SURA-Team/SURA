"""Rotina `backfill_search_text` contra o PostgreSQL (SPEC-033, T010; pesquisa R2).

As mensagens gravadas sem `search_text` (como as de antes da migracao `chat033`) passam a
ser achadas depois da rotina; a excluida continua sem texto buscavel; varios lotes; rodar
de novo nao muda nada; a configuracao invalida nao grava nada; a linha de log nao leva
texto nem identificador de mensagem. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import json
import logging

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_history import seed_messages
from chat_search import create_group_api, found_ids, search_text_of
from sqlalchemy import Engine, text

from chat_api.infrastructure.database.session import create_session_factory
from chat_api.jobs import backfill_search_text as job

pytestmark = requires_postgres


class _Lines(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def _logger() -> tuple[logging.Logger, _Lines]:
    logger = logging.getLogger("teste.backfill_search_text")
    logger.handlers.clear()
    handler = _Lines()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, handler


def _without_search_text(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM messages WHERE search_text IS NULL")
        ).scalar_one()


def test_preenche_em_lotes_e_as_antigas_passam_a_ser_achadas(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    # Gravadas direto no banco, sem `search_text`, como antes da migracao.
    seed_messages(clean_engine, group_id, "dono", 7)
    with clean_engine.begin() as connection:
        connection.execute(
            text("UPDATE messages SET body = 'Chave do **Depósito** ' || seq WHERE seq <= 7")
        )
        deleted_id = connection.execute(
            text(
                "UPDATE messages SET deleted_at = clock_timestamp(),"
                " deleted_by_user_id = author_user_id, deletion_reason = 'author'"
                " WHERE seq = 7 RETURNING id"
            )
        ).scalar_one()
    assert found_ids(chat_app, "u-2", q="deposito") == []

    logger, handler = _logger()
    code = job.main(
        session_factory=create_session_factory(clean_engine),
        logger=logger,
        environ={job.BATCH_SIZE_ENV: "2"},
    )

    assert code == 0
    assert len(found_ids(chat_app, "u-2", q="deposito", limit=100)) == 6
    # A excluida nao ganha texto buscavel (ADR-059, item 6).
    assert search_text_of(clean_engine, str(deleted_id)) is None
    [line] = handler.lines
    record = json.loads(line)
    assert record["eventType"] == "chat_search_backfill_finished"
    assert record["updated"] == 6
    assert record["batches"] == 3
    assert "Depósito" not in line and "deposito" not in line
    assert group_id not in line


def test_rodar_de_novo_nao_muda_nada(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    seed_messages(clean_engine, group_id, "dono", 3)
    factory = create_session_factory(clean_engine)

    first = job.run_backfill(factory, batch_size=10)
    second = job.run_backfill(factory, batch_size=10)

    assert (first.updated, first.batches) == (3, 1)
    assert (second.updated, second.batches, second.failed) == (0, 0, False)
    assert _without_search_text(clean_engine) == 0


def test_configuracao_invalida_nao_grava_nada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    seed_messages(clean_engine, group_id, "dono", 2)
    logger, handler = _logger()

    for value in ("0", "abc", "10001"):
        code = job.main(
            session_factory=create_session_factory(clean_engine),
            logger=logger,
            environ={job.BATCH_SIZE_ENV: value},
        )
        assert code == 1

    assert _without_search_text(clean_engine) == 2
    assert all(
        json.loads(line)["eventType"] == "chat_search_backfill_failed" for line in handler.lines
    )
