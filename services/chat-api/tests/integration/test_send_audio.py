"""Envio de audio gravado no app (SPEC-029, T041; cenarios 3.1 e 3.2; pesquisa R2 e R3).
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_attachments import M4A, attachment_url, group, message_of, rows, send
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_threads import sent
from sqlalchemy import Engine

from chat_api.domain.attachment import MAX_AUDIO_SIZE_BYTES

pytestmark = requires_postgres


def test_cenario_3_1_audio_chega_com_a_duracao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put(
        "f-aud", content_type=M4A, size_bytes=48_000, name="gravacao.m4a"
    )

    message = sent(
        send(
            chat_app,
            group_id,
            "dono",
            "audio",
            [{"fileId": "f-aud", "durationSeconds": 42}],
        )
    )

    [attachment] = message_of(chat_app, group_id, message["id"], "u-ana")["attachments"]
    assert attachment == {
        "id": message["attachments"][0]["id"],
        "type": "audio",
        "status": "available",
        "contentType": M4A,
        "sizeBytes": 48_000,
        "durationSeconds": 42,
    }
    assert rows(
        clean_engine,
        "SELECT duration_seconds, name FROM message_attachments WHERE message_id = :id",
        id=message["id"],
    ) == [(42, None)]
    url = attachment_url(chat_app, group_id, message["id"], attachment["id"], "u-ana")
    assert url.status_code == 200


@pytest.mark.parametrize(
    "attachment",
    [
        {"fileId": "f-aud"},
        {"fileId": "f-aud", "durationSeconds": 0},
        {"fileId": "f-aud", "durationSeconds": 301},
    ],
)
def test_cenario_3_2_audio_sem_duracao_ou_acima_de_5_minutos_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine, attachment: dict[str, Any]
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-aud", content_type=M4A)

    assert_error(
        send(chat_app, group_id, "dono", "audio", [attachment]), 400, "VALIDATION_ERROR"
    )
    assert rows(clean_engine, "SELECT count(*) FROM messages") == [(0,)]
    assert chat_app.files.linked == []


@pytest.mark.parametrize(
    "overrides",
    [{"content_type": "audio/mpeg"}, {"size_bytes": MAX_AUDIO_SIZE_BYTES + 1}],
)
def test_audio_fora_do_formato_ou_do_teto_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine, overrides: dict[str, Any]
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-aud", **{"content_type": M4A, **overrides})

    assert_error(
        send(
            chat_app,
            group_id,
            "dono",
            "audio",
            [{"fileId": "f-aud", "durationSeconds": 5}],
        ),
        400,
        "VALIDATION_ERROR",
    )
