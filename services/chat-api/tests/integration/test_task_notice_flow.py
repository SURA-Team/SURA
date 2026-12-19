"""Aviso "Fulano criou a tarefa X" de ponta a ponta no banco (SPEC-030, T068; cenarios
5.1 e 5.2; N9; pesquisa R7). O Gerenciamento de Tarefas e o dublê do contrato
(`FakeTasks`). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import json
import logging
from datetime import timedelta

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_mentions import message_count
from chat_pins import assert_error
from chat_reactions import general_channel_with, message_in_list
from chat_realtime import create_group
from chat_task_notices import TASK_TITLE, notice_rows, publish, put_task
from sqlalchemy import Engine

from chat_api.infrastructure.interaction_log import INTERACTION_LOGGER_NAME

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    return create_group(engine, "u-1", "u-2", "u-3")


def test_cenario_5_1_aviso_com_origem_para_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    task_id = put_task(chat_app, "u-1", conversation_id=group_id)

    response = publish(chat_app, group_id, "u-1", task_id)

    assert response.status_code == 201, response.text
    notice = response.json()["data"]
    # Todos os participantes veem o aviso, de autoria de quem criou.
    for user_id in ("u-2", "u-3"):
        seen = message_in_list(chat_app, group_id, notice["id"], user_id)
        assert seen["kind"] == "taskCreated"
        assert seen["task"] == {"taskId": task_id, "title": TASK_TITLE}
        assert seen["author"]["id"] == "u-1"
    assert notice_rows(clean_engine) == 1


def test_cenario_5_2_aviso_sem_origem_do_comando_tarefa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    task_id = put_task(chat_app, "u-1", conversation_id=None)

    response = publish(chat_app, group_id, "u-1", task_id)

    assert response.status_code == 201, response.text
    assert response.json()["data"]["task"]["taskId"] == task_id


@pytest.mark.parametrize(
    "case", ["de-outra-pessoa", "antiga", "de-outra-conversa", "inexistente"]
)
def test_n9_tarefa_que_nao_confere_responde_404_sem_gravar(
    chat_app: ChatTestApp, clean_engine: Engine, case: str
) -> None:
    group_id = _group(chat_app, clean_engine)
    other_id = create_group(clean_engine, "u-1", "u-2")
    task_id = {
        "de-outra-pessoa": lambda: put_task(chat_app, "u-2", conversation_id=group_id),
        "antiga": lambda: put_task(
            chat_app, "u-1", conversation_id=group_id, age=timedelta(minutes=11)
        ),
        "de-outra-conversa": lambda: put_task(chat_app, "u-1", conversation_id=other_id),
        "inexistente": lambda: "tsk-nenhuma",
    }[case]()

    response = publish(chat_app, group_id, "u-1", task_id)

    assert_error(response, 404, "TASK_NOT_FOUND")
    assert message_count(clean_engine, group_id) == 0
    assert notice_rows(clean_engine) == 0


def test_n9_repeticao_devolve_o_mesmo_aviso_sem_consultar_de_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    task_id = put_task(chat_app, "u-1", conversation_id=group_id)
    first = publish(chat_app, group_id, "u-1", task_id)
    calls = chat_app.tasks.calls
    # Mesmo depois dos 10 minutos, a repeticao nao duplica nem recusa.
    put_task(chat_app, "u-1", conversation_id=group_id, age=timedelta(hours=1), task_id=task_id)

    second = publish(chat_app, group_id, "u-1", task_id)

    assert second.status_code == 200, second.text
    assert second.json()["data"]["id"] == first.json()["data"]["id"]
    assert chat_app.tasks.calls == calls
    assert message_count(clean_engine, group_id) == 1
    assert notice_rows(clean_engine) == 1


def test_mesma_tarefa_em_outra_conversa_sem_origem_vira_outro_aviso(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    other_id = create_group(clean_engine, "u-1", "u-2")
    task_id = put_task(chat_app, "u-1")

    assert publish(chat_app, group_id, "u-1", task_id).status_code == 201
    assert publish(chat_app, other_id, "u-1", task_id).status_code == 201
    assert notice_rows(clean_engine) == 2


def test_canal_em_que_a_pessoa_nao_publica_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    general_id = general_channel_with(clean_engine, "u-1")
    task_id = put_task(chat_app, "u-1", conversation_id=general_id)

    response = publish(chat_app, general_id, "u-1", task_id)

    assert_error(response, 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    assert message_count(clean_engine, general_id) == 0


def test_sem_resposta_do_gerenciamento_de_tarefas_nada_e_gravado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    chat_app.tasks.down = True

    response = publish(chat_app, group_id, "u-1", "tsk-1")

    assert response.status_code == 503
    assert message_count(clean_engine, group_id) == 0


def test_aviso_nao_e_enviado_pelo_envio_comum(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)

    response = chat_app.client.post(
        f"/api/v1/chat/conversations/{group_id}/messages",
        json={"clientMessageId": "8f0d7a43-5d2b-4c1e-9b36-3e2a4b5c6d7e", "kind": "taskCreated"},
        headers={"Authorization": "Bearer u-1"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "kind"}


class _Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.INFO)
        self.items: list[dict] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.items.append(json.loads(record.getMessage()))


def test_log_sem_o_titulo_da_tarefa(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    task_id = put_task(chat_app, "u-1", conversation_id=group_id)
    # O logger das interacoes escreve no stdout sem propagar: o handler vai nele.
    # Outro teste da suite pode desligar os loggers existentes (configuracao de
    # logging com disable_existing_loggers); religa durante a captura.
    logger = logging.getLogger(INTERACTION_LOGGER_NAME)
    handler = _Records()
    disabled, level = logger.disabled, logger.level
    logger.disabled = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    try:
        publish(chat_app, group_id, "u-1", task_id)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
        logger.disabled = disabled

    [record] = [r for r in handler.items if r.get("eventType") == "chat_task_notice"]
    assert record["outcome"] == "published"
    assert record["taskId"] == task_id
    assert TASK_TITLE not in json.dumps(handler.items)
