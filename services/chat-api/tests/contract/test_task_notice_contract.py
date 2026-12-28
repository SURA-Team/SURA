"""Contrato de `publishTaskNotice` e `getMessageReference` (SPEC-030, T066).

As respostas conferem com o Contrato OpenAPI de Chat: o aviso e um `Message` com
`kind: taskCreated` e `task`, sem `body`; a referencia, so identificadores e a situacao.
O Gerenciamento de Tarefas e o dublê do contrato (`FakeTasks`). Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_realtime import create_group
from chat_receipts import send
from chat_task_notices import TASK_TITLE, publish, put_task, reference
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.fixture
def group_id(chat_app: ChatTestApp, clean_engine: Engine) -> str:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    return create_group(clean_engine, "u-1", "u-2")


def test_aviso_publicado_201_e_repetido_200(chat_app: ChatTestApp, group_id: str) -> None:
    task_id = put_task(chat_app, "u-1", conversation_id=group_id)

    created = publish(chat_app, group_id, "u-1", task_id)
    repeated = publish(chat_app, group_id, "u-1", task_id)

    assert created.status_code == 201, created.text
    assert repeated.status_code == 200, repeated.text
    for response in (created, repeated):
        assert_openapi_schema(response.json(), "MessageEnvelope")
    data = created.json()["data"]
    assert data["kind"] == "taskCreated"
    assert data["task"] == {"taskId": task_id, "title": TASK_TITLE}
    assert "body" not in data
    assert repeated.json()["data"]["id"] == data["id"]


def test_entrada_sem_task_id_responde_400(chat_app: ChatTestApp, group_id: str) -> None:
    response = chat_app.client.post(
        f"/api/v1/chat/conversations/{group_id}/task-notices",
        json={"taskId": ""},
        headers=token("u-1"),
    )

    assert response.status_code == 400
    assert_openapi_schema(response.json(), "Error")


def test_tarefa_que_nao_confere_responde_404_task_not_found(
    chat_app: ChatTestApp, group_id: str
) -> None:
    response = publish(chat_app, group_id, "u-1", "tsk-inexistente")

    assert_error(response, 404, "TASK_NOT_FOUND")
    assert_openapi_schema(response.json(), "Error")


def test_conversa_de_que_nao_participa_responde_404(
    chat_app: ChatTestApp, group_id: str
) -> None:
    chat_app.users.put("u-9")
    task_id = put_task(chat_app, "u-9")

    response = publish(chat_app, group_id, "u-9", task_id)

    assert_error(response, 404, "CONVERSATION_NOT_FOUND")


def test_sem_resposta_do_gerenciamento_de_tarefas_responde_503(
    chat_app: ChatTestApp, group_id: str
) -> None:
    chat_app.tasks.down = True

    response = publish(chat_app, group_id, "u-1", "tsk-1")

    assert response.status_code == 503
    assert_openapi_schema(response.json(), "Error")


def test_referencia_200_so_com_identificadores_e_situacao(
    chat_app: ChatTestApp, clean_engine: Engine, group_id: str
) -> None:
    message = send(clean_engine, group_id, "u-1", "texto que nao sai")

    response = reference(chat_app, group_id, message.id, "u-2")

    assert response.status_code == 200, response.text
    assert_openapi_schema(response.json(), "MessageReference")
    assert response.json()["data"] == {
        "conversationId": group_id,
        "messageId": message.id,
        "seq": message.seq,
        "state": "available",
    }


def test_referencia_que_a_pessoa_nao_abre_responde_404(
    chat_app: ChatTestApp, clean_engine: Engine, group_id: str
) -> None:
    message = send(clean_engine, group_id, "u-1")
    chat_app.users.put("u-9")

    response = reference(chat_app, group_id, message.id, "u-9")

    assert response.status_code == 404
    assert_openapi_schema(response.json(), "Error")
