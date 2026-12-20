"""Seguranca do filtro do perfil restrito na presenca (SPEC-027, T024 e T042; FR-005a;
ADR-050, item 2; ADR-045, item 6).

Quem nao tem `chat.restrictedProfiles.contact` nunca recebe `online` nem `away` de quem
tem `chat.restrictedProfile.apply`: nem no estado inicial nem nas mudancas. Com a
permissao, recebe. Marcacao que nao pode ser conferida (Servico de Usuarios fora do ar
ou colega fora do diretorio) da `hidden`. A marcacao vem do diretorio do Servico de
Usuarios, pelo cache de perfis da SPEC-023. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeUsers
from chat_database import requires_postgres
from chat_presence import (
    connect_as,
    next_presence,
    no_event,
    presence_app,
    subscribe,
    sweep_after_grace,
    wait_rows,
)
from chat_realtime import add_active_member, wait_listening
from sqlalchemy import Engine

from chat_api.domain.permissions import (
    RESTRICTED_PROFILE_APPLY,
    RESTRICTED_PROFILES_CONTACT,
)

pytestmark = requires_postgres


@pytest.fixture
def users() -> FakeUsers:
    users = FakeUsers()
    users.put("viewer")
    users.put("lider")
    users.put("restrito", chat_permissions=[RESTRICTED_PROFILE_APPLY])
    users.put("comum")
    return users


@pytest.fixture
def app(clean_engine: Engine, users: FakeUsers) -> Iterator[ChatTestApp]:
    for user_id in ("viewer", "lider", "restrito", "comum", "fora-do-diretorio"):
        add_active_member(clean_engine, user_id)
    instance = presence_app(clean_engine, users)
    with instance.client:
        wait_listening(instance)
        yield instance


def test_sem_permissao_nunca_ve_o_restrito(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    with connect_as(app, "viewer") as viewer:
        subscribe(viewer, "restrito", "comum")
        assert next_presence(viewer) == {"restrito": "hidden", "comum": "away"}
        with connect_as(app, "restrito"):
            wait_rows(clean_engine, "restrito", open_rows=1)
            no_event(viewer)
        wait_rows(clean_engine, "restrito", open_rows=0)
        sweep_after_grace(app)
        no_event(viewer)


def test_sem_permissao_estado_inicial_com_o_restrito_conectado(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    with connect_as(app, "restrito"), connect_as(app, "viewer") as viewer:
        wait_rows(clean_engine, "restrito", open_rows=1)
        subscribe(viewer, "restrito")
        assert next_presence(viewer) == {"restrito": "hidden"}


def test_com_permissao_ve_online_e_ausente(app: ChatTestApp, clean_engine: Engine) -> None:
    with connect_as(app, "lider", RESTRICTED_PROFILES_CONTACT) as leader:
        subscribe(leader, "restrito")
        assert next_presence(leader) == {"restrito": "away"}
        with connect_as(app, "restrito"):
            assert next_presence(leader) == {"restrito": "online"}
        wait_rows(clean_engine, "restrito", open_rows=0)
        sweep_after_grace(app)
        assert next_presence(leader) == {"restrito": "away"}


def test_os_dois_ao_mesmo_tempo_recebem_cada_um_o_seu(app: ChatTestApp) -> None:
    with (
        connect_as(app, "viewer") as viewer,
        connect_as(app, "lider", RESTRICTED_PROFILES_CONTACT) as leader,
    ):
        subscribe(viewer, "restrito")
        subscribe(leader, "restrito")
        assert next_presence(viewer) == {"restrito": "hidden"}
        assert next_presence(leader) == {"restrito": "away"}
        with connect_as(app, "restrito"):
            assert next_presence(leader) == {"restrito": "online"}
            no_event(viewer)


def test_colega_nao_restrito_aparece_para_os_dois(app: ChatTestApp) -> None:
    with (
        connect_as(app, "viewer") as viewer,
        connect_as(app, "lider", RESTRICTED_PROFILES_CONTACT) as leader,
    ):
        subscribe(viewer, "comum")
        subscribe(leader, "comum")
        assert next_presence(viewer) == {"comum": "away"}
        assert next_presence(leader) == {"comum": "away"}


def test_marcacao_nao_conferida_da_hidden(app: ChatTestApp, users: FakeUsers) -> None:
    with connect_as(app, "lider", RESTRICTED_PROFILES_CONTACT) as leader:
        subscribe(leader, "fora-do-diretorio")
        assert next_presence(leader) == {"fora-do-diretorio": "hidden"}
        users.down = True
        subscribe(leader, "novo-sem-cache")
        assert next_presence(leader) == {"novo-sem-cache": "hidden"}
