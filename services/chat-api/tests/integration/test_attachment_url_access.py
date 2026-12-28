"""Acesso ao conteudo do anexo (SPEC-029, T020; cenarios 1.6 a 1.9; pesquisa R5). Rodam
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_attachments import attachment_statuses, attachment_url, files, group, send
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_realtime import add_member, create_group
from chat_threads import delete_message, sent
from sqlalchemy import Engine, text

from chat_api.domain.attachment import FileStatus, ReadUrlOutcome

pytestmark = requires_postgres


def _image(
    chat_app: ChatTestApp, engine: Engine, **put: object
) -> tuple[str, str, str]:
    group_id = group(chat_app, engine)
    chat_app.files.put("f-1", **put)  # type: ignore[arg-type]
    message = sent(send(chat_app, group_id, "dono", "image", files("f-1")))
    return group_id, message["id"], message["attachments"][0]["id"]


def test_cenario_1_6_participante_recebe_url_de_15_minutos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)

    response = attachment_url(chat_app, group_id, message_id, attachment_id, "u-ana")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["success"] is True
    data = payload["data"]
    assert set(data) == {"url", "expiresAt"}
    assert data["url"].startswith("https://arquivos.test/f-1")
    assert data["expiresAt"].endswith("Z")


def test_cenario_1_7_quem_nao_participa_recebe_404_da_conversa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)
    chat_app.users.put("u-fora")

    assert_error(
        attachment_url(chat_app, group_id, message_id, attachment_id, "u-fora"),
        404,
        "CONVERSATION_NOT_FOUND",
    )
    assert chat_app.files.read_calls == []


def test_anexo_de_outra_mensagem_ou_inexistente_da_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)
    chat_app.files.put("f-2")
    other = sent(send(chat_app, group_id, "dono", "image", files("f-2")))

    for target in (str(uuid.uuid4()), other["attachments"][0]["id"]):
        assert_error(
            attachment_url(chat_app, group_id, message_id, target, "u-ana"),
            404,
            "MESSAGE_NOT_FOUND",
        )
    # A mensagem de outra conversa, com o id da conversa errado.
    second_group = create_group(clean_engine, "dono", "u-ana")
    assert_error(
        attachment_url(chat_app, second_group, message_id, attachment_id, "u-ana"),
        404,
        "MESSAGE_NOT_FOUND",
    )


def test_attachment_id_fora_do_formato_da_400(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, _ = _image(chat_app, clean_engine)

    assert_error(
        attachment_url(chat_app, group_id, message_id, "nao-e-uuid", "u-ana"),
        400,
        "VALIDATION_ERROR",
    )


def test_cenario_1_8_em_verificacao_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(
        chat_app, clean_engine, status=FileStatus.QUARANTINED
    )

    error = assert_error(
        attachment_url(chat_app, group_id, message_id, attachment_id, "u-ana"),
        409,
        "FILE_IN_QUARANTINE",
    )

    assert error["message"] == "O arquivo ainda está em verificação."


def test_leitura_de_anexo_em_verificacao_ja_liberado_atualiza_o_estado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(
        chat_app, clean_engine, status=FileStatus.QUARANTINED
    )
    chat_app.files.outcomes["f-1"] = ReadUrlOutcome.RELEASED

    response = attachment_url(chat_app, group_id, message_id, attachment_id, "u-ana")

    assert response.status_code == 200, response.text
    assert attachment_statuses(clean_engine, message_id) == ["available"]


def test_cenario_1_9_mensagem_excluida_nao_serve_o_anexo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)

    delete_message(chat_app, group_id, message_id, "dono")

    assert_error(
        attachment_url(chat_app, group_id, message_id, attachment_id, "u-ana"),
        404,
        "MESSAGE_NOT_FOUND",
    )


def test_reprovado_da_404_ate_para_o_autor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)
    with clean_engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE message_attachments SET status = 'rejected' WHERE message_id = :id"
            ),
            {"id": message_id},
        )

    assert_error(
        attachment_url(chat_app, group_id, message_id, attachment_id, "dono"),
        404,
        "MESSAGE_NOT_FOUND",
    )


def test_mensagem_de_antes_da_entrada_nao_e_visivel(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)
    chat_app.users.put("u-novo")
    add_member(clean_engine, group_id, "u-novo")

    assert_error(
        attachment_url(chat_app, group_id, message_id, attachment_id, "u-novo"),
        404,
        "MESSAGE_NOT_FOUND",
    )


def test_files_api_fora_do_ar_responde_503(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id, attachment_id = _image(chat_app, clean_engine)
    chat_app.files.down = True

    response = attachment_url(chat_app, group_id, message_id, attachment_id, "u-ana")

    assert response.status_code == 503
