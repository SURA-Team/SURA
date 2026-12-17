"""Limpeza dos tickets vencidos e fechamento das conexoes vencidas (SPEC-024, T065;
pesquisa R12).

A rotina `chat-member-reconciliation` apaga os tickets vencidos, mesmo com o Servico de
Usuarios fora do ar, e a instancia fecha com `connection.closing` `expired` a conexao que
passou do prazo, na verificacao periodica. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from chat_app import ChatTestApp, FakeUsers
from chat_database import requires_postgres
from chat_realtime import connect, now, open_ticket, receive_json_within, unit_of_work
from sqlalchemy import Engine, text
from starlette.testclient import WebSocketDisconnect

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.realtime import issue_ticket

pytestmark = requires_postgres


def _tickets(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM realtime_tickets")).scalar_one()


def test_reconciliacao_apaga_so_os_tickets_vencidos(clean_engine: Engine) -> None:
    with unit_of_work(clean_engine)() as repos:
        for minutes_ago in (5, 2):
            repos.realtime.save_ticket(
                issue_ticket(now() - timedelta(minutes=minutes_ago), now()), "u-1", "s-1"
            )
        repos.realtime.save_ticket(issue_ticket(now(), now() + timedelta(minutes=15)), "u-1", "s-1")
    users = FakeUsers()
    reconciliation = MemberReconciliation(
        users, unit_of_work(clean_engine), MemberSyncService(unit_of_work(clean_engine))
    )

    report = reconciliation.run_pass("corr-1")

    assert report.expired_tickets_deleted == 2
    assert _tickets(clean_engine) == 1


def test_limpeza_acontece_mesmo_sem_o_servico_de_usuarios(clean_engine: Engine) -> None:
    with unit_of_work(clean_engine)() as repos:
        repos.realtime.save_ticket(
            issue_ticket(now() - timedelta(minutes=5), now()), "u-1", "s-1"
        )
    users = FakeUsers(down=True)
    reconciliation = MemberReconciliation(
        users, unit_of_work(clean_engine), MemberSyncService(unit_of_work(clean_engine))
    )

    with pytest.raises(DependencyUnavailableError):
        reconciliation.run_pass("corr-1")

    assert _tickets(clean_engine) == 0


def test_instancia_fecha_a_conexao_vencida_com_expired(realtime_app: ChatTestApp) -> None:
    open_ticket(realtime_app, "u-1")  # ticket que nao sera usado
    # Com 2 s, o token vale de 1 a 2 s (o `exp` e um segundo inteiro), e nao vence antes do
    # pedido do ticket.
    with connect(realtime_app, "u-1", expires_in_seconds=2) as websocket:
        later = now() + timedelta(seconds=3)
        closed = realtime_app.run(lambda: realtime_app.realtime.registry.close_expired(later))

        assert closed == 1
        event = receive_json_within(websocket)
        assert event["type"] == "connection.closing"
        assert event["data"] == {"reason": "expired"}
        with pytest.raises(WebSocketDisconnect):
            receive_json_within(websocket)
    assert realtime_app.realtime.registry.count() == 0
