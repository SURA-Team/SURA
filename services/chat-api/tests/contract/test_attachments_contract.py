"""Contrato dos anexos (SPEC-029, T016): `sendMessage` com `attachments`, a `Message` com
`MessageAttachment` e as recusas, conferidos contra o Contrato OpenAPI de Chat.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_attachments import attachment_url, files, group, send
from chat_database import requires_postgres
from chat_pins import assert_error
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

from chat_api.domain.attachment import FileStatus

pytestmark = requires_postgres


def test_envio_de_imagem_documento_e_audio_segue_o_esquema(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-img")
    chat_app.files.put("f-doc", content_type="application/pdf", name="contrato.pdf")
    chat_app.files.put("f-aud", content_type="audio/mp4", status=FileStatus.QUARANTINED)

    responses = [
        send(chat_app, group_id, "dono", "image", files("f-img"), body="legenda"),
        send(chat_app, group_id, "dono", "document", files("f-doc")),
        send(
            chat_app,
            group_id,
            "dono",
            "audio",
            [{"fileId": "f-aud", "durationSeconds": 7}],
        ),
    ]

    for response in responses:
        assert response.status_code == 201, response.text
        assert_openapi_schema(response.json(), "MessageEnvelope")
    document = responses[1].json()["data"]["attachments"][0]
    audio = responses[2].json()["data"]["attachments"][0]
    assert document["name"] == "contrato.pdf"
    assert "durationSeconds" not in document
    assert (audio["durationSeconds"], audio["status"]) == (7, "verifying")
    assert "name" not in audio


@pytest.mark.parametrize(
    "payload",
    [
        {"kind": "image", "attachments": None},
        {"kind": "image", "attachments": []},
        {"kind": "image", "attachments": [{"fileId": ""}]},
        {"kind": "image", "attachments": [{"fileId": "x" * 65}]},
        {"kind": "image", "attachments": [{"fileId": "f", "extra": 1}]},
        {"kind": "audio", "attachments": [{"fileId": "f", "durationSeconds": 301}]},
        {"kind": "audio", "attachments": [{"fileId": "f", "durationSeconds": None}]},
        {"kind": "text", "body": "oi", "attachments": [{"fileId": "f"}]},
        {"kind": "image"},
    ],
)
def test_attachments_fora_do_contrato_da_400(
    chat_app: ChatTestApp, clean_engine: Engine, payload: dict[str, Any]
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f")

    response = chat_app.client.post(
        f"/api/v1/chat/conversations/{group_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), **payload},
        headers={"Authorization": "Bearer dono"},
    )

    error = assert_error(response, 400, "VALIDATION_ERROR")
    # O campo recusado e o mais interno, como nos outros campos aninhados (ADR-011).
    assert error["details"]["field"] in {
        "attachments",
        "fileId",
        "durationSeconds",
        "extra",
    }
    assert_openapi_schema(response.json(), "Error")


@pytest.mark.parametrize("kind", ["document", "audio"])
def test_legenda_no_documento_ou_audio_da_400_em_body(
    chat_app: ChatTestApp, clean_engine: Engine, kind: str
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f", content_type="application/pdf")
    attachment: dict[str, Any] = {"fileId": "f"}
    if kind == "audio":
        attachment["durationSeconds"] = 3

    error = assert_error(
        send(chat_app, group_id, "dono", kind, [attachment], body="oi"),
        400,
        "VALIDATION_ERROR",
    )
    assert error["details"] == {"field": "body"}


def test_409_em_verificacao_segue_o_esquema_de_erro(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f", status=FileStatus.QUARANTINED)
    message = send(chat_app, group_id, "dono", "image", files("f")).json()["data"]

    response = attachment_url(
        chat_app, group_id, message["id"], message["attachments"][0]["id"], "u-ana"
    )

    assert_error(response, 409, "FILE_IN_QUARANTINE")
    assert_openapi_schema(response.json(), "Error")
