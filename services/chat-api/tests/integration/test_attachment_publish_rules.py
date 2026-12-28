"""Os anexos seguem as regras de quem publica (SPEC-029, T052; cenario 1.11; pesquisa
R2): a recusa vem antes de qualquer chamada ao Servico de Arquivos e nada e gravado.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_attachments import files, group, rows, send
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_reactions import general_channel_with
from chat_threads import sent
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_canal_geral_sem_permissao_de_publicar_recusa_o_anexo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-ana")
    general_id = general_channel_with(clean_engine, "u-ana")
    chat_app.files.put("f-1", uploaded_by_id="u-ana")

    assert_error(
        send(chat_app, general_id, "u-ana", "image", files("f-1")), 403, "FORBIDDEN"
    )

    assert chat_app.files.tokens == [] and chat_app.files.linked == []
    assert rows(clean_engine, "SELECT count(*) FROM messages") == [(0,)]


def test_quem_nao_participa_nao_envia_anexo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.users.put("u-fora")
    chat_app.files.put("f-1", uploaded_by_id="u-fora")

    response = send(chat_app, group_id, "u-fora", "image", files("f-1"))

    assert response.status_code == 404
    assert chat_app.files.linked == []


def test_arquivo_de_outra_pessoa_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-da-ana", uploaded_by_id="u-ana")

    error = assert_error(
        send(chat_app, group_id, "dono", "image", files("f-da-ana")),
        400,
        "VALIDATION_ERROR",
    )

    assert error["details"] == {"field": "attachments"}
    assert chat_app.files.linked == []


def test_servico_de_arquivos_fora_do_ar_responde_503_sem_gravar(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    chat_app.files.down = True

    response = send(chat_app, group_id, "dono", "image", files("f-1"))

    assert response.status_code == 503
    assert rows(clean_engine, "SELECT count(*) FROM messages") == [(0,)]


def test_mencao_na_legenda_e_recusada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")

    error = assert_error(
        send(
            chat_app,
            group_id,
            "dono",
            "image",
            files("f-1"),
            body="olha @Ana",
            mentions=[{"type": "user", "userId": "u-ana", "offset": 5, "length": 4}],
        ),
        400,
        "VALIDATION_ERROR",
    )
    assert error["details"]["field"] == "mentions"


def test_imagem_pode_responder_em_thread(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    root = chat_app.client.post(
        f"/api/v1/chat/conversations/{group_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "raiz"},
        headers={"Authorization": "Bearer dono"},
    ).json()["data"]
    chat_app.files.put("f-1", uploaded_by_id="u-ana")

    reply = sent(
        send(
            chat_app, group_id, "u-ana", "image", files("f-1"), threadRootId=root["id"]
        )
    )

    assert reply["threadRootId"] == root["id"]
    assert len(reply["attachments"]) == 1
