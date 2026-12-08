"""Rotina de reconciliacao da participacao (T036; pesquisa R3).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

from chat_app import FakeUsers
from chat_database import requires_postgres
from sqlalchemy import Engine, text

from chat_api.application.member_reconciliation import PAGE_SIZE, MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.database import create_session_factory
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.jobs import reconcile_members

pytestmark = requires_postgres


def _reconciliation(engine: Engine, users: FakeUsers) -> MemberReconciliation:
    unit_of_work = PostgresUnitOfWork(create_session_factory(engine))
    return MemberReconciliation(users, unit_of_work, MemberSyncService(unit_of_work))


def _members(engine: Engine) -> dict[str, tuple[str, str | None]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT user_id, status, property_id FROM chat_members")
        ).all()
    return {row[0]: (row[1], row[2]) for row in rows}


def _general_members(engine: Engine) -> set[str]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT p.user_id FROM conversation_participants p"
                " JOIN conversations c ON c.id = p.conversation_id"
                " WHERE c.channel_kind = 'general' AND p.left_at IS NULL"
            )
        ).scalars()
        return set(rows)


def test_carga_inicial_percorre_todas_as_paginas(clean_engine: Engine) -> None:
    users = FakeUsers()
    total = PAGE_SIZE * 2 + 5
    for i in range(total):
        users.put(f"u-{i:03d}", "active", f"p-{i % 3}")
    users.put("convidado", "invited")

    report = _reconciliation(clean_engine, users).run_pass("corr-1")

    assert report.checked == total and report.changed == total
    assert not report.failures
    assert len(_general_members(clean_engine)) == total
    assert "convidado" not in _members(clean_engine)
    assert users.page_size_seen == [PAGE_SIZE, PAGE_SIZE, PAGE_SIZE]


def test_corrige_propriedade_e_situacao(clean_engine: Engine) -> None:
    users = FakeUsers()
    users.put("u-1", "active", "p-1")
    users.put("u-2", "active", "p-1")
    reconciliation = _reconciliation(clean_engine, users)
    reconciliation.run_pass(None)

    users.put("u-1", "active", "p-2")  # transferido sem aviso
    users.put("u-2", "inactive")  # inativado sem aviso
    report = reconciliation.run_pass(None)

    assert _members(clean_engine) == {"u-1": ("active", "p-2"), "u-2": ("inactive", None)}
    assert _general_members(clean_engine) == {"u-1"}
    assert report.changed == 2 and report.inactivated == 1


def test_quem_sumiu_da_lista_e_conferido_um_a_um(clean_engine: Engine) -> None:
    users = FakeUsers()
    for user_id in ("u-1", "u-2", "u-3"):
        users.put(user_id, "active", None)
    reconciliation = _reconciliation(clean_engine, users)
    reconciliation.run_pass(None)

    users.put("u-1", "blocked")  # situacao que nao muda a participacao
    del users.entries["u-2"]  # usuario que nao existe mais
    users.lookups.clear()
    report = reconciliation.run_pass(None)

    assert users.lookups == [["u-1", "u-2"]]
    assert _general_members(clean_engine) == {"u-1", "u-3"}
    assert _members(clean_engine)["u-2"] == ("inactive", None)
    assert report.unchanged_other_status == 1


def test_segunda_passagem_nao_muda_nada(clean_engine: Engine) -> None:
    users = FakeUsers()
    users.put("u-1", "active", "p-1")
    users.put("u-2", "active", None)
    reconciliation = _reconciliation(clean_engine, users)
    reconciliation.run_pass(None)
    with clean_engine.connect() as connection:
        before = connection.execute(text("SELECT count(*) FROM conversation_history")).scalar()

    report = reconciliation.run_pass(None)

    with clean_engine.connect() as connection:
        after = connection.execute(text("SELECT count(*) FROM conversation_history")).scalar()
    assert report.changed == 0
    assert before == after


def test_respeita_aviso_mais_novo_ja_aplicado(clean_engine: Engine) -> None:
    unit_of_work = PostgresUnitOfWork(create_session_factory(clean_engine))
    future = datetime(2999, 1, 1, tzinfo=UTC)
    MemberSyncService(unit_of_work).apply(
        "u-1", MemberState(MemberStatus.ACTIVE, "p-2", future), None
    )
    users = FakeUsers()
    users.put("u-1", "active", "p-2")

    report = _reconciliation(clean_engine, users).run_pass(None)

    assert report.changed == 0
    assert _members(clean_engine)["u-1"] == ("active", "p-2")


class _Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def _logger() -> tuple[logging.Logger, _Records]:
    handler = _Records()
    logger = logging.getLogger("tests.chat_api.reconcile_members")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, handler


def test_job_registra_o_resumo_sem_dado_pessoal(clean_engine: Engine) -> None:
    users = FakeUsers()
    users.put("u-1", "active", "p-1")

    logger, handler = _logger()
    exit_code = reconcile_members.main(_reconciliation(clean_engine, users), logger)

    record = json.loads(handler.messages[-1])
    assert exit_code == 0
    assert record["eventType"] == "chat_member_reconciliation_finished"
    assert record["checked"] == 1 and record["changed"] == 1
    assert "Nome u-1" not in json.dumps(record)


def test_job_com_usuarios_fora_termina_com_erro(clean_engine: Engine) -> None:
    users = FakeUsers(down=True)

    logger, handler = _logger()
    exit_code = reconcile_members.main(_reconciliation(clean_engine, users), logger)

    record = json.loads(handler.messages[-1])
    assert exit_code == 1
    assert record["eventType"] == "chat_member_reconciliation_failed"
    assert record["dependency"] == "users-api"


def test_leitura_da_lista_anterior_a_um_aviso_nao_o_desfaz(clean_engine: Engine) -> None:
    """Regressao: a reconciliacao usa o momento em que leu a lista de Usuarios."""

    unit_of_work = PostgresUnitOfWork(create_session_factory(clean_engine))
    sync = MemberSyncService(unit_of_work)
    sync.apply("u-1", MemberState(MemberStatus.ACTIVE, "p-2", datetime(2030, 1, 1, tzinfo=UTC)), None)
    users = FakeUsers()
    users.put("u-1", "active", "p-1")  # lista lida antes da transferencia
    reconciliation = MemberReconciliation(
        users, unit_of_work, sync, clock=lambda: datetime(2029, 12, 31, tzinfo=UTC)
    )

    report = reconciliation.run_pass(None)

    assert report.changed == 0
    assert _members(clean_engine)["u-1"] == ("active", "p-2")
