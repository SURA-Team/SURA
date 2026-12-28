"""Pessoas do filtro da busca (SPEC-033, T035; cenario 3.6; pesquisa R5; plano, N4).

`listSearchPeople` devolve so quem esteve na conversa enquanto a pessoa podia le-la
(sobreposicao dos periodos, em `seq`), mais a propria pessoa: quem entrou depois da saida
dela, quem saiu antes da entrada dela e quem so esta em conversa alheia ficam de fora, e
a conversa excluida de Solicitacoes nao conta. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_search import BASE, add, create_group_api, leave, people_data, remove, send
from sqlalchemy import Engine

pytestmark = requires_postgres


def _ids(chat_app: ChatTestApp, user_id: str, **params: object) -> set[str]:
    return {item["id"] for item in people_data(chat_app, user_id, limit=100, **params)["items"]}


def test_cenario_3_6_so_quem_esteve_junto_enquanto_a_pessoa_lia(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-eu", "u-antes")
    send(chat_app, group_id, "dono", "primeira")
    remove(chat_app, group_id, "dono", "u-antes")  # saiu antes de u-tarde entrar
    send(chat_app, group_id, "dono", "segunda")
    leave(chat_app, group_id, "u-eu")
    send(chat_app, group_id, "dono", "terceira")
    add(chat_app, group_id, "dono", "u-depois")  # entrou depois da saida de u-eu
    create_group_api(chat_app, "u-alheio", "u-outro")  # conversa que u-eu nunca leu

    assert _ids(chat_app, "u-eu") == {"dono", "u-eu", "u-antes"}
    assert _ids(chat_app, "u-depois") == {"dono", "u-depois"}
    assert _ids(chat_app, "u-antes") == {"dono", "u-eu", "u-antes"}


def test_quem_entrou_sem_mensagem_nova_ainda_esta_junto_de_quem_esta_na_conversa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-eu")
    add(chat_app, group_id, "dono", "u-novo")

    assert _ids(chat_app, "u-eu") == {"dono", "u-eu", "u-novo"}


def test_solicitacao_excluida_nao_conta_e_o_trecho_filtra_pelo_nome(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-eu", name="Eu Mesmo")
    chat_app.users.put("u-pede", name="Pedro Álvares")
    chat_app.users.put("u-ana", name="Ana Souza")
    create_group_api(chat_app, "u-eu", "u-ana")
    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "u-eu"}, headers=token("u-pede")
    )
    conversation_id = response.json()["data"]["id"]
    send(chat_app, conversation_id, "u-pede", "Oi")

    assert _ids(chat_app, "u-eu") == {"u-eu", "u-ana", "u-pede"}
    assert _ids(chat_app, "u-eu", search="alva") == {"u-pede"}

    deleted = chat_app.client.delete(
        f"{BASE}/conversation-requests/{conversation_id}", headers=token("u-eu")
    )
    assert deleted.status_code == 204, deleted.text
    assert _ids(chat_app, "u-eu") == {"u-eu", "u-ana"}


def test_sem_conversa_so_a_propria_pessoa(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    chat_app.users.put("u-so")
    assert _ids(chat_app, "u-so") == {"u-so"}
