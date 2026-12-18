"""Aviso de propriedade inativada, CHAT 22.19 (SPEC-026, T038; cenario 2.6; pesquisa R4).

O passo da reconciliacao grava um `propertyInactivated` e
`conversations.property_inactivated_at` na primeira vez que ve a propriedade inativa; a
segunda passagem nao grava de novo; a propriedade ativa limpa a coluna sem item; nova
inativacao gera item novo. O item aparece a quem participou do canal em qualquer periodo
e nao a quem nunca participou, e o canal continua legivel. Estrutura sem resposta nao
grava nada, e a passagem termina com codigo 1.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import json
import logging

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import list_messages, seed_messages
from chat_realtime import now, unit_of_work
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.jobs import reconcile_members

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def _sync(chat_app: ChatTestApp, user_id: str, property_id: str) -> None:
    chat_app.users.put(user_id, "active", property_id)
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        user_id, MemberState(MemberStatus.ACTIVE, property_id, now()), None
    )


def _reconciliation(chat_app: ChatTestApp) -> MemberReconciliation:
    unit_of_work = PostgresUnitOfWork(chat_app.session_factory)
    return MemberReconciliation(
        chat_app.users,
        unit_of_work,
        MemberSyncService(unit_of_work),
        structure=chat_app.structure,
    )


def _channel(engine: Engine, property_id: str) -> str:
    with unit_of_work(engine)() as repos:
        channel = repos.conversations.get_property_channel(property_id)
    assert channel is not None
    return channel.id


def _state(engine: Engine, channel_id: str) -> tuple[bool, int]:
    """Se a coluna esta preenchida e quantos `propertyInactivated` o canal tem."""

    with engine.connect() as connection:
        marked = connection.execute(
            text(
                "SELECT property_inactivated_at IS NOT NULL FROM conversations"
                " WHERE id = CAST(:id AS uuid)"
            ),
            {"id": channel_id},
        ).scalar_one()
        count = connection.execute(
            text(
                "SELECT count(*) FROM conversation_history"
                " WHERE conversation_id = CAST(:id AS uuid) AND action = 'propertyInactivated'"
            ),
            {"id": channel_id},
        ).scalar_one()
    return bool(marked), int(count)


def _prepare(chat_app: ChatTestApp, clean_engine: Engine) -> str:
    """Canal da p-1 com mensagens e ninguem lotado: u-1 foi transferido para a p-2."""

    chat_app.structure.put_property("p-1")
    chat_app.structure.put_property("p-2")
    _sync(chat_app, "u-1", "p-1")
    channel_id = _channel(clean_engine, "p-1")
    seed_messages(clean_engine, channel_id, "u-1", 3)
    _sync(chat_app, "u-1", "p-2")
    chat_app.users.put("u-fora", "active", "p-2")
    _sync(chat_app, "u-fora", "p-2")
    return channel_id


def test_cenario_2_6_grava_uma_vez_limpa_na_reativacao_e_grava_de_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    channel_id = _prepare(chat_app, clean_engine)
    reconciliation = _reconciliation(chat_app)

    report = reconciliation.run_pass("corr-1")
    assert _state(clean_engine, channel_id) == (False, 0)
    assert report.property_channels_checked == 2 and report.properties_inactivated == 0

    chat_app.structure.put_property("p-1", status="inactive")
    report = reconciliation.run_pass("corr-2")
    assert _state(clean_engine, channel_id) == (True, 1)
    assert report.properties_inactivated == 1

    report = reconciliation.run_pass("corr-3")  # segunda passagem: nada novo
    assert _state(clean_engine, channel_id) == (True, 1)
    assert report.properties_inactivated == 0

    chat_app.structure.put_property("p-1", status="active")
    report = reconciliation.run_pass("corr-4")  # reativacao: limpa, sem item
    assert _state(clean_engine, channel_id) == (False, 1)
    assert report.properties_reactivated == 1

    chat_app.structure.put_property("p-1", status="inactive")
    reconciliation.run_pass("corr-5")  # nova inativacao: item novo
    assert _state(clean_engine, channel_id) == (True, 2)


def test_cenario_2_6_aviso_a_quem_participou_e_nao_a_quem_nunca_participou(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    channel_id = _prepare(chat_app, clean_engine)
    chat_app.structure.put_property("p-1", status="inactive")
    _reconciliation(chat_app).run_pass(None)

    response = chat_app.client.get(f"{BASE}/{channel_id}/history", headers=token("u-1"))
    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    for item in items:
        assert_openapi_schema(item, "HistoryItem")
    # O aviso e posterior a saida de u-1, mas vai a quem participou em qualquer periodo.
    [notice] = [item for item in items if item["action"] == "propertyInactivated"]
    assert set(notice) == {"id", "action", "occurredAt"}

    never = chat_app.client.get(f"{BASE}/{channel_id}/history", headers=token("u-fora"))
    assert never.status_code == 404
    assert never.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"

    # O canal continua com o historico legivel, so leitura (caso de borda).
    messages = list_messages(chat_app, channel_id, "u-1")
    assert [m["seq"] for m in messages.json()["data"]["items"]] == [1, 2, 3]
    detail = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-1")).json()["data"]
    assert detail["readOnly"] is True
    assert detail["property"]["status"] == "inactive"


class _Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def test_sem_estrutura_nada_e_gravado_e_a_passagem_termina_com_codigo_1(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    channel_id = _prepare(chat_app, clean_engine)
    chat_app.structure.put_property("p-1", status="inactive")
    chat_app.structure.down = True

    handler = _Records()
    logger = logging.getLogger("tests.chat_api.property_inactivated")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    exit_code = reconcile_members.main(_reconciliation(chat_app), logger)

    assert exit_code == 1
    assert _state(clean_engine, channel_id) == (False, 0)
    record = json.loads(handler.messages[-1])
    assert record["propertyLookupUnavailable"] == "org-api"
    assert record["propertiesInactivated"] == 0
