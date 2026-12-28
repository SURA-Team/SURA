"""Textos e destino dos avisos de tarefa (SPEC-037, T027; cenarios 3.1 e 3.5; FR-007).

Os textos sao os do frame TAR 37.10. O push mostra so o tipo do aviso e quem fez a acao:
nenhum tipo `tasks.*` aceita `params`, e por isso o titulo e a descricao da tarefa nem
chegam ao Servico de Notificacoes (SC-003). O silencio das conversas do Chat nao existe
para tarefas (cenario 3.5): o aviso de tarefa e do modulo `tasks` e nao tem parametro de
conversa.
"""

from __future__ import annotations

import pytest

from notifications_api.domain.catalog import (
    CATALOG,
    SCREEN_TASK_DETAIL,
    TASK_ASSIGNED,
    TASK_CHANGE_TYPES,
    TASK_COMPLETED,
    TASK_DEADLINE_TYPES,
    TASK_DUE_DATE_CHANGED,
    TASK_DUE_EVE,
    TASK_DUE_TODAY,
    TASK_OVERDUE,
    TASK_REASSIGNED,
    TASK_RETURNED,
    GroupContext,
    InvalidParamsError,
    PushText,
)

TASK_TYPES = (*TASK_CHANGE_TYPES, *TASK_DEADLINE_TYPES)
ACTOR = "Carla Souza"

# TAR 37.10: titulo e texto do push com o autor.
CHANGE_PUSH = {
    TASK_ASSIGNED: ("Carla Souza te enviou uma tarefa", "Toque para ver os detalhes."),
    TASK_COMPLETED: (
        "Carla Souza concluiu uma tarefa",
        "Uma tarefa que você enviou foi concluída.",
    ),
    TASK_RETURNED: ("Carla Souza devolveu uma tarefa", "Toque para ver o motivo."),
    TASK_REASSIGNED: (
        "Carla Souza passou uma tarefa para outra pessoa",
        "Essa tarefa não está mais com você.",
    ),
    TASK_DUE_DATE_CHANGED: (
        "Carla Souza mudou o prazo de uma tarefa",
        "Toque para ver o novo prazo.",
    ),
}
DEADLINE_PUSH = {
    TASK_DUE_EVE: ("Prazo amanhã", "Você tem uma tarefa com prazo para amanhã."),
    TASK_DUE_TODAY: ("Prazo hoje", "Uma tarefa sua vence hoje."),
    TASK_OVERDUE: ("Tarefa atrasada", "O prazo de uma tarefa sua venceu."),
}
DEADLINE_GROUPED = {
    TASK_DUE_EVE: "3 tarefas com prazo amanhã",
    TASK_DUE_TODAY: "3 tarefas com prazo hoje",
    TASK_OVERDUE: "3 tarefas atrasadas",
}


def test_os_oito_tipos_estao_no_catalogo_do_modulo_tasks() -> None:
    assert len(TASK_TYPES) == 8
    for notification_type in TASK_TYPES:
        entry = CATALOG.get(notification_type)
        assert entry.module == "tasks"
        assert entry.in_center is True
        # Sem `params` (D2): nada da tarefa alem do identificador.
        assert entry.allowed_params == frozenset()
        assert entry.push_params == frozenset()


@pytest.mark.parametrize("notification_type", sorted(CHANGE_PUSH))
def test_push_de_mudanca_tem_o_autor_e_o_texto_do_frame(notification_type: str) -> None:
    entry = CATALOG.get(notification_type)

    push = entry.render_push({}, ACTOR)

    assert (push.title, push.body) == CHANGE_PUSH[notification_type]


@pytest.mark.parametrize("notification_type", sorted(CHANGE_PUSH))
def test_push_de_mudanca_sem_autor_usa_o_titulo_do_tipo(notification_type: str) -> None:
    entry = CATALOG.get(notification_type)

    push = entry.render_push({}, None)

    assert push == PushText(entry.title, CHANGE_PUSH[notification_type][1])
    # A frase sem autor, na central (a transferencia feita pelo sistema, cenario 2.1).
    assert entry.render_summary({}, None)
    assert ACTOR in entry.render_summary({}, ACTOR)


def test_atribuicao_pelo_sistema_diz_que_a_tarefa_foi_passada() -> None:
    entry = CATALOG.get(TASK_ASSIGNED)

    assert entry.render_summary({}, None) == "Uma tarefa foi passada para você."


@pytest.mark.parametrize("notification_type", sorted(DEADLINE_PUSH))
def test_push_de_prazo_tem_o_texto_do_frame(notification_type: str) -> None:
    entry = CATALOG.get(notification_type)
    title, body = DEADLINE_PUSH[notification_type]

    assert entry.render_push({}, None) == PushText(title, body)
    assert entry.render_summary({}, None) == body
    assert entry.push_grouped(GroupContext(1, {notification_type: 1}, None)) == PushText(
        title, body
    )


@pytest.mark.parametrize("notification_type", sorted(DEADLINE_GROUPED))
def test_push_agrupado_de_prazo_tem_a_quantidade(notification_type: str) -> None:
    entry = CATALOG.get(notification_type)

    push = entry.push_grouped(GroupContext(3, {notification_type: 3}, None))

    assert push == PushText(
        DEADLINE_GROUPED[notification_type], "Toque para ver em Minhas tarefas."
    )


@pytest.mark.parametrize("notification_type", TASK_TYPES)
def test_toque_abre_o_detalhe_da_tarefa(notification_type: str) -> None:
    target = CATALOG.get(notification_type).target("task-37", {})

    assert target.screen == SCREEN_TASK_DETAIL
    assert dict(target.params) == {"taskId": "task-37"}


@pytest.mark.parametrize("notification_type", TASK_TYPES)
def test_titulo_e_descricao_da_tarefa_sao_recusados(notification_type: str) -> None:
    # FR-007 e SC-003: quem publicar o titulo ou a descricao recebe 400.
    entry = CATALOG.get(notification_type)

    for param in ("title", "taskTitle", "description", "conversationId"):
        with pytest.raises(InvalidParamsError):
            entry.validate_params({param: "Repor o frigobar do 4º andar"})


@pytest.mark.parametrize("notification_type", TASK_TYPES)
def test_nenhum_texto_le_algo_alem_do_autor_e_da_quantidade(notification_type: str) -> None:
    # Cenario 3.1: os textos nao dependem de nada da tarefa, so do autor e do grupo.
    entry = CATALOG.get(notification_type)
    texts = [
        entry.render_push({}, ACTOR),
        entry.render_push({}, None),
        entry.push_grouped(GroupContext(2, {notification_type: 2}, ACTOR)),
    ]

    for push in texts:
        assert "Repor" not in push.title and "Repor" not in push.body
