"""Busca no historico, historia 1 (SPEC-033, T013): cenarios 1.1, 1.3 e 1.4.

- 1.1: resultados de todas as conversas da pessoa, das mais recentes para as mais
  antigas, com trecho, autor, conversa e data; `seq` leva a janela da conversa.
- 1.3: sem diferenca de maiusculas, minusculas e acentos ("deposito" acha "Depósito"),
  pelo comeco das palavras e em frase; o texto sem os simbolos de formatacao.
- 1.4: nenhuma mensagem com a palavra: pagina vazia.

Tambem: `search_text` gravado no envio e na edicao (T009). Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import edit
from chat_search import (
    create_group_api,
    found_ids,
    search_data,
    search_text_of,
    send,
)
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_cenario_1_1_resultados_de_todas_as_conversas_do_mais_recente_ao_mais_antigo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("dono", name="Ana")
    chat_app.users.put("u-2", name="Bruno")
    group_a = create_group_api(chat_app, "dono", "u-2", name="Recepção")
    group_b = create_group_api(chat_app, "u-2", "dono", name="Cozinha")
    first = send(chat_app, group_a, "dono", "Escala da semana")
    send(chat_app, group_a, "dono", "Outro assunto")
    second = send(chat_app, group_b, "u-2", "A escala mudou")
    third = send(chat_app, group_a, "u-2", "Escala nova publicada")

    data = search_data(chat_app, "dono", q="escala")

    assert [item["message"]["id"] for item in data["items"]] == [
        third["id"],
        second["id"],
        first["id"],
    ]
    by_id = {item["message"]["id"]: item for item in data["items"]}
    assert by_id[second["id"]]["conversation"]["name"] == "Cozinha"
    assert by_id[second["id"]]["message"]["author"]["name"] == "Bruno"
    assert by_id[third["id"]]["excerpt"] == "Escala nova publicada"
    # O `seq` do resultado abre a conversa na mensagem (`aroundSeq`, SPEC-026; cenario 1.2).
    seq = by_id[first["id"]]["message"]["seq"]
    window = chat_app.client.get(
        f"/api/v1/chat/conversations/{group_a}/messages",
        params={"aroundSeq": seq},
        headers=token("dono"),
    )
    assert window.status_code == 200, window.text
    assert first["id"] in [item["id"] for item in window.json()["data"]["items"]]


def test_cenario_1_3_sem_diferenca_de_caixa_e_acento(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    sent = send(chat_app, group_id, "dono", "A chave do **Depósito** fica aqui")

    for q in ("deposito", "DEPÓSITO", "Depo", "chave do dep", "CHAVE  do\nDeposito"):
        assert found_ids(chat_app, "u-2", q=q) == [sent["id"]], q
    # Comeco da palavra, em frase e na ordem (pesquisa R1; pendencia 1 da PO).
    for q in ("posito", "do chave", "chave deposito"):
        assert found_ids(chat_app, "u-2", q=q) == [], q


def test_cenario_1_3_simbolos_viram_espaco_url_e_numero(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    sent = send(chat_app, group_id, "dono", "Veja www.exemplo.com.br, total R$ 10,50")

    for q in ("exemplo", "www.exemplo", "10,50", "10 50"):
        assert found_ids(chat_app, "u-2", q=q) == [sent["id"]], q


def test_cenario_1_4_nenhuma_mensagem_com_a_palavra(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    send(chat_app, group_id, "dono", "Bom dia")

    assert search_data(chat_app, "u-2", q="escala") == {"items": [], "nextCursor": None}


def test_texto_buscado_com_operador_do_postgresql_nao_quebra(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    sent = send(chat_app, group_id, "dono", "chave do deposito")

    assert found_ids(chat_app, "u-2", q="chave & | ! ( ) : * <-> '") == [sent["id"]]
    assert found_ids(chat_app, "u-2", q="'; DROP TABLE messages; --") == []


def test_search_text_gravado_no_envio_e_na_edicao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    sent = send(chat_app, group_id, "dono", "Chave do **Depósito**")
    assert search_text_of(clean_engine, sent["id"]) == "chave do deposito"

    response = edit(chat_app, group_id, sent["id"], "dono", body="Senha _NOVA_ do cofre")
    assert response.status_code == 200, response.text

    assert search_text_of(clean_engine, sent["id"]) == "senha nova do cofre"
