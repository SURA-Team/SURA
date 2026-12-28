"""Permissao de quem recebe, resolvida no ticket (SPEC-027, T040 e T041; ADR-062, itens
2 e 3).

O ticket guarda se o `Principal` tinha `chat.restrictedProfiles.contact`; a conexao usa
esse valor ate o prazo dela, e a permissao retirada vale na conexao seguinte. Sem a Auth
API, `createRealtimeTicket` responde 503 e nao ha conexao. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeUsers, jwt_headers
from chat_database import requires_postgres
from chat_presence import connect_as, next_presence, presence_app, subscribe
from chat_realtime import TICKETS, add_active_member, wait_listening
from sqlalchemy import Engine, text

from chat_api.api.dependencies import get_permission_resolver
from chat_api.application.errors import DependencyUnavailableError
from chat_api.domain.permissions import (
    RESTRICTED_PROFILE_APPLY,
    RESTRICTED_PROFILES_CONTACT,
)

pytestmark = requires_postgres


@pytest.fixture
def app(clean_engine: Engine) -> Iterator[ChatTestApp]:
    users = FakeUsers()
    users.put("lider")
    users.put("restrito", chat_permissions=[RESTRICTED_PROFILE_APPLY])
    for user_id in ("lider", "restrito"):
        add_active_member(clean_engine, user_id)
    instance = presence_app(clean_engine, users)
    with instance.client:
        wait_listening(instance)
        yield instance


def _ticket_flags(engine: Engine) -> list[bool]:
    with engine.connect() as connection:
        return list(
            connection.execute(
                text(
                    "SELECT can_contact_restricted FROM realtime_tickets ORDER BY expires_at"
                )
            ).scalars()
        )


def test_ticket_com_e_sem_a_permissao_muda_o_que_a_conexao_recebe(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    with connect_as(app, "lider", RESTRICTED_PROFILES_CONTACT) as leader:
        subscribe(leader, "restrito")
        assert next_presence(leader) == {"restrito": "away"}
    # A permissao foi retirada: vale na conexao seguinte.
    with connect_as(app, "lider") as leader:
        subscribe(leader, "restrito")
        assert next_presence(leader) == {"restrito": "hidden"}
    assert _ticket_flags(clean_engine) == [True, False]


class _AuthDown:
    def resolve(self, access_token: str, correlation_id: str | None) -> None:
        raise DependencyUnavailableError("auth-api")


def test_sem_auth_api_nao_ha_ticket_nem_conexao(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    app.client.app.dependency_overrides[get_permission_resolver] = _AuthDown  # type: ignore[attr-defined]
    response = app.client.post(
        TICKETS, headers=jwt_headers("lider", RESTRICTED_PROFILES_CONTACT)
    )
    assert response.status_code == 503
    assert _ticket_flags(clean_engine) == []
