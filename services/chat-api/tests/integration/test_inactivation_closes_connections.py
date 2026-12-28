"""Inativacao fecha as conexoes em tempo real (SPEC-024, T050 e T053; cenario 2.4, FR-008).

`syncChatMember` com `status: inactive` envia `connection.closing` com `userInactivated`
e fecha todas as conexoes do colaborador, tambem as mantidas por outra instancia; depois
disso o pedido de ticket dele e recusado. Uma falha no aviso nao desfaz a sincronizacao.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app, jwt_headers
from chat_database import postgres_url, requires_postgres
from chat_realtime import (
    TICKETS,
    connect,
    receive_json_within,
    unit_of_work,
    wait_listening,
)
from sqlalchemy import Engine
from starlette.testclient import WebSocketDisconnect

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus

pytestmark = requires_postgres

T1 = "2026-12-08T10:00:00Z"
T2 = "2026-12-08T11:00:00Z"


@pytest.fixture
def two_instances(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    users.put("u-1")
    apps = [
        build_chat_app(
            clean_engine, realtime=True, database_url=postgres_url(), users=users,
            structure=structure,
        )
        for _ in range(2)
    ]
    with apps[0].client, apps[1].client:
        for app in apps:
            wait_listening(app)
        yield apps[0], apps[1]


def _sync(app: ChatTestApp, status: str, at: str) -> None:
    response = app.client.put(
        "/api/v1/chat/members/u-1",
        json={"status": status, "propertyId": None, "effectiveAt": at},
    )
    assert response.status_code == 204


def test_inativacao_fecha_as_conexoes_nas_duas_instancias(
    two_instances: tuple[ChatTestApp, ChatTestApp],
) -> None:
    a, b = two_instances
    _sync(a, "active", T1)

    with connect(a, "u-1") as on_a, connect(b, "u-1", session_id="sessao-2") as on_b:
        _sync(a, "inactive", T2)

        for websocket in (on_a, on_b):
            event = receive_json_within(websocket)
            assert event["type"] == "connection.closing"
            assert event["data"] == {"reason": "userInactivated"}
            with pytest.raises(WebSocketDisconnect) as closed:
                receive_json_within(websocket)
            assert closed.value.code == 1000

    assert a.realtime.registry.count() == 0
    assert b.realtime.registry.count() == 0
    refused = a.client.post(TICKETS, headers=jwt_headers("u-1"))
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


class _BrokenCloser:
    def close_user_connections(
        self, user_id: str, reason: str, correlation_id: str | None
    ) -> None:
        raise RuntimeError("aviso fora do ar")


class _Log:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def close_user_failure(self, *, correlation_id: str | None, error_type: str) -> None:
        self.failures.append(error_type)

    def fanout(self, **_: object) -> None: ...

    def fanout_skipped(self, **_: object) -> None: ...


def test_falha_no_aviso_nao_desfaz_a_sincronizacao(clean_engine: Engine) -> None:
    from datetime import UTC, datetime

    log = _Log()
    service = MemberSyncService(
        unit_of_work(clean_engine), connections=_BrokenCloser(), log=log
    )
    at = datetime(2026, 12, 8, 11, tzinfo=UTC)

    result = service.apply("u-1", MemberState(MemberStatus.INACTIVE, None, at), "corr-1")

    assert not result.ignored
    assert log.failures == ["RuntimeError"]
    with unit_of_work(clean_engine)() as repos:
        stored = repos.members.get("u-1")
    assert stored is not None and stored.status is MemberStatus.INACTIVE
