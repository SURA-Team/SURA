"""Apoio aos testes do historico e da rolagem (SPEC-026).

- `seed_messages`: grava muitas mensagens de uma vez, direto no banco, com o mesmo `seq`
  e as mesmas colunas da conversa que o envio grava (`last_seq`, `last_message_at` e
  `last_activity_at`). Serve para as conversas de 500 e de 10.000 mensagens.
- `list_messages`: chama `listConversationMessages` pelo cliente de teste.
- `assert_messages_response`: confere a resposta 200 de `listConversationMessages` contra
  o esquema da propria operacao no Contrato OpenAPI de Chat, que nao e um componente.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from chat_app import ChatTestApp, token
from contract_schemas import OPENAPI_URI, _validate
from sqlalchemy import Engine, text

MESSAGES = "/api/v1/chat/conversations/{}/messages"
_MESSAGES_PATH = "/chat/conversations/{conversationId}/messages"


def seed_messages(engine: Engine, conversation_id: str, author_user_id: str, count: int) -> int:
    """Grava `count` mensagens de `author_user_id` no fim da conversa; devolve o `last_seq`."""

    with engine.begin() as connection:
        last_seq = connection.execute(
            text("SELECT last_seq FROM conversations WHERE id = CAST(:id AS uuid) FOR UPDATE"),
            {"id": conversation_id},
        ).scalar_one()
        connection.execute(
            text(
                """
                INSERT INTO messages (
                    id, conversation_id, seq, author_user_id, client_message_id, body, created_at
                )
                SELECT gen_random_uuid(), CAST(:id AS uuid), :last_seq + n, :author,
                       gen_random_uuid(), 'mensagem ' || (:last_seq + n), clock_timestamp()
                FROM generate_series(1, :count) AS n
                """
            ),
            {"id": conversation_id, "last_seq": last_seq, "author": author_user_id, "count": count},
        )
        connection.execute(
            text(
                """
                UPDATE conversations
                SET last_seq = :last_seq,
                    last_message_at = clock_timestamp(),
                    last_activity_at = clock_timestamp()
                WHERE id = CAST(:id AS uuid)
                """
            ),
            {"id": conversation_id, "last_seq": last_seq + count},
        )
    return last_seq + count


def list_messages(
    chat_app: ChatTestApp, conversation_id: str, user_id: str, **params: Any
) -> Any:
    return chat_app.client.get(
        MESSAGES.format(conversation_id), params=params, headers=token(user_id)
    )


def assert_messages_response(payload: Any) -> None:
    """Resposta 200 de `listConversationMessages`, com o `Message` de cada item."""

    pointer = (
        "/paths/"
        + quote(_MESSAGES_PATH.replace("~", "~0").replace("/", "~1"), safe="~")
        + "/get/responses/200/content/application~1json/schema"
    )
    _validate(payload, f"{OPENAPI_URI}#{pointer}")
