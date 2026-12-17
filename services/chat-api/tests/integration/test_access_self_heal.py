"""Correcao da participacao no acesso do colaborador (T035; SC-002, pesquisa R3).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from datetime import UTC, datetime

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"


def _property_ids(chat_app: ChatTestApp) -> set[str]:
    response = chat_app.client.get(LIST, headers=token("u-1"))
    assert response.status_code == 200, response.text
    # So os canais de que participa hoje: o da propriedade antiga continua na lista, so
    # para leitura, depois da transferencia (SPEC-026, DEC-086 q1).
    return {
        item["property"]["id"]
        for item in response.json()["data"]["items"]
        if item.get("channelKind") == "property" and "leftAt" not in item["viewer"]
    }


def _sync(chat_app: ChatTestApp, property_id: str) -> None:
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        "u-1",
        MemberState(MemberStatus.ACTIVE, property_id, datetime(2026, 12, 1, tzinfo=UTC)),
        None,
    )


def test_aviso_perdido_e_corrigido_no_proximo_acesso(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "p-antiga")
    # A transferencia aconteceu em Usuarios, mas o aviso ao Chat nao chegou.
    chat_app.users.put("u-1", "active", "p-nova")

    assert _property_ids(chat_app) == {"p-nova"}
    with chat_app.session_factory() as session:
        stored = session.execute(
            text("SELECT property_id FROM chat_members WHERE user_id = 'u-1'")
        ).scalar()
    assert stored == "p-nova"


def test_primeiro_acesso_sem_aviso_entra_nos_canais(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active", "p-1")
    assert _property_ids(chat_app) == {"p-1"}


def test_inativado_sem_aviso_recebe_lista_vazia_e_sai_dos_canais(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "p-1")
    chat_app.users.put("u-1", "inactive")

    response = chat_app.client.get(LIST, headers=token("u-1"))

    assert response.json()["data"] == {"items": [], "nextCursor": None}
    with chat_app.session_factory() as session:
        current = session.execute(
            text(
                "SELECT count(*) FROM conversation_participants"
                " WHERE user_id = 'u-1' AND left_at IS NULL"
            )
        ).scalar()
    assert current == 0


def test_uma_consulta_a_usuarios_por_acesso(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active", "p-1")
    chat_app.client.get(LIST, headers=token("u-1"))
    assert chat_app.users.lookups == [["u-1"]]


def test_sem_usuarios_a_lista_responde_503(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "p-1")
    chat_app.users.down = True

    response = chat_app.client.get(LIST, headers=token("u-1"))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_cadastro_em_cache_nao_desfaz_aviso_mais_novo(chat_app: ChatTestApp) -> None:
    """Regressao: a correcao no acesso usa o momento da leitura, e nao o de agora.

    O cadastro fica no cache por 60 s (pesquisa R4). Um aviso `syncChatMember` que chega
    depois da leitura vence o cadastro guardado.
    """

    from chat_app import FakeFiles

    from chat_api.api.dependencies import get_profile_resolver
    from chat_api.application.profile_resolver import ProfileResolver

    shared = ProfileResolver(
        users=chat_app.users, structure=chat_app.structure, files=FakeFiles()
    )
    chat_app.client.app.dependency_overrides[get_profile_resolver] = lambda: shared
    chat_app.users.put("u-1", "active", "p-1")
    assert _property_ids(chat_app) == {"p-1"}  # le e guarda o cadastro com p-1

    # A transferencia chega depois da leitura; o Servico de Usuarios ja mudou.
    chat_app.users.put("u-1", "active", "p-2")
    response = chat_app.client.put(
        "/api/v1/chat/members/u-1",
        json={"status": "active", "propertyId": "p-2",
              "effectiveAt": datetime.now(UTC).isoformat()},
    )
    assert response.status_code == 204

    # Ainda dentro dos 60 s do cache, com o cadastro antigo guardado.
    assert _property_ids(chat_app) == {"p-2"}
