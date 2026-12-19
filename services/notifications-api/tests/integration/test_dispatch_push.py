"""Push de cada tipo e agrupamento no celular (SPEC-040, T032 e T036; cenarios 1.1 e 1.6).

Cenario 1.1: um push por aparelho, com o titulo e o texto do catalogo e o autor quando
houver, para cada tipo desta spec e para os dois tipos de teste (um do Chat, fora da
central, e um de Tarefas, dentro dela). Nenhum valor de `params` vai no push.

Cenario 1.6: o segundo aviso do grupo usa a mesma chave de cartao, sem som e com a
quantidade; grupos diferentes nao se juntam; o tipo fora da central usa `pendingCount`; a
chave do cartao tem ate 64 bytes, o limite do iPhone.

O despacho e o imediato, depois do 202, com o emissor simulado.
"""

from __future__ import annotations

from typing import Any

import pytest
from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import select
from stubs import TEST_CATALOG, TEST_CHAT_TYPE, TEST_TASKS_TYPE

from notifications_api.domain.catalog import (
    GROUPED_TARGET,
    TASK_CHANGE_TYPES,
    TASK_DEADLINE_TYPES,
)
from notifications_api.domain.notification import CARD_KEY_MAX_BYTES
from notifications_api.infrastructure.database import NotificationModel

pytestmark = requires_postgres

RECIPIENT = "user-3"
ACTOR = "user-7"
ACTOR_NAME = "Ana Souza"

# Um evento valido de cada tipo, com `params` que nao podem aparecer no push.
CASES: dict[str, dict[str, Any]] = {
    "users.invitationCancelled": {
        "item": "user-91",
        "actor": ACTOR,
        "params": {
            "invitedEmail": "marina.souza@exemplo.com",
            "reason": "sector_inactivated",
            "propertyName": "Hotel Batel",
            "resourceName": "Recepção",
        },
    },
    "files.fileReleased": {"item": "file-1", "params": {"fileName": "Planta Hotel Batel"}},
    "files.fileRejected": {"item": "file-2", "params": {"fileName": "Contrato secreto"}},
    "profile.photoRejected": {"item": "file-3", "params": {}},
    "files.emergencyAccessOpened": {
        "item": "emergency-1",
        "params": {
            "folderId": "folder-1",
            "folderName": "Contratos",
            "openedTime": "14:02",
            "expiresTime": "15:02",
        },
    },
    # SPEC-028: o push do Chat le o nome da conversa; aqui so o tipo, que o texto nao mostra.
    "chat.message": {"item": "conversa-2", "actor": ACTOR, "params": {"conversationType": "direct"}},
    "chat.mention": {"item": "conversa-2", "actor": ACTOR, "params": {"conversationType": "direct"}},
    "chat.everyoneMention": {
        "item": "conversa-2",
        "actor": ACTOR,
        "params": {"conversationType": "direct"},
    },
    "chat.request": {"item": "conversa-2", "actor": ACTOR, "params": {}},
    TEST_CHAT_TYPE: {
        "item": "conversa-1",
        "actor": ACTOR,
        "params": {"conversationName": "Recepção Batel"},
    },
    TEST_TASKS_TYPE: {
        "item": "task-1",
        "actor": ACTOR,
        "params": {"taskTitle": "Trocar lâmpada do quarto 12"},
    },
    # SPEC-037: os avisos de mudanca tem autor; os de prazo, nao (D2 e D9).
    **{
        notification_type: {"item": "task-37", "actor": ACTOR, "params": {}}
        for notification_type in TASK_CHANGE_TYPES
    },
    **{
        notification_type: {"item": "task-37", "params": {}}
        for notification_type in TASK_DEADLINE_TYPES
    },
}


def _setup(app: NotificationsTestApp) -> None:
    app.users.put(RECIPIENT)
    app.users.put(ACTOR, name=ACTOR_NAME)
    register_device(app, RECIPIENT, "aparelho-android", "token-android", "android")
    register_device(app, RECIPIENT, "aparelho-iphone", "token-iphone", "ios")


def test_o_catalogo_de_teste_cobre_todos_os_tipos() -> None:
    assert set(CASES) == TEST_CATALOG.types


@pytest.mark.parametrize("notification_type", sorted(CASES))
def test_cada_tipo_gera_um_push_por_aparelho_com_o_texto_do_catalogo(
    dispatch_app: NotificationsTestApp, notification_type: str
) -> None:
    _setup(dispatch_app)
    case = CASES[notification_type]
    entry = TEST_CATALOG.get(notification_type)
    actor_name = ACTOR_NAME if case.get("actor") else None

    publish(
        dispatch_app,
        event(
            "evento-1",
            notification_type,
            dispatch_app.clock.now,
            [RECIPIENT],
            case["item"],
            params=case["params"],
            actor_id=case.get("actor"),
        ),
    )

    sent = dispatch_app.push.sent
    assert sorted(item.device.push_token for item in sent) == ["token-android", "token-iphone"]
    expected = entry.render_push(case["params"], actor_name)
    for item in sent:
        message = item.message
        assert (message.title, message.body) == (expected.title, expected.body)
        assert message.data["type"] == notification_type
        assert message.data["module"] == entry.module
        assert message.data["itemId"] == case["item"]
        assert message.data["screen"] == entry.target(case["item"], case["params"]).screen
        assert ("notificationId" in message.data) is entry.in_center
        assert message.with_sound is True
        # Conteudo minimo (FR-007 e SC-003): nenhum valor de `params` no push.
        pushed = [message.title, message.body, *message.data.values()]
        for name, value in case["params"].items():
            # O identificador do destino do toque vai nos dados, nunca no texto (SPEC-002).
            is_target_id = name in entry.target_id_params
            texts = [message.title, message.body] if is_target_id else pushed
            assert all(value not in text for text in texts), (name, value)


def test_o_autor_aparece_no_push_quando_o_tipo_o_usa(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "t-1",
            TEST_TASKS_TYPE,
            dispatch_app.clock.now,
            [RECIPIENT],
            "task-1",
            params={"taskTitle": "Conferir o cofre"},
            actor_id=ACTOR,
        ),
    )

    assert {item.message.body for item in dispatch_app.push.sent} == {
        "Ana Souza atribuiu uma tarefa a você."
    }


def test_o_push_da_central_traz_o_aviso_gravado(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "f-1",
            "files.fileReleased",
            dispatch_app.clock.now,
            [RECIPIENT],
            "file-1",
            params={"fileName": "Planta"},
        ),
    )

    with dispatch_app.session_factory() as session:
        [notification] = session.scalars(select(NotificationModel))
    for item in dispatch_app.push.sent:
        assert item.message.data["notificationId"] == str(notification.id)
        assert item.message.data["fileId"] == "file-1"


def test_tipo_fora_da_central_envia_o_push_sem_gravar_aviso(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event("c-1", TEST_CHAT_TYPE, dispatch_app.clock.now, [RECIPIENT], "conversa-1"),
    )

    assert len(dispatch_app.push.sent) == 2
    with dispatch_app.session_factory() as session:
        assert list(session.scalars(select(NotificationModel))) == []


# Agrupamento (cenario 1.6; D7)


def _file(app: NotificationsTestApp, key: str, kind: str, item: str, group: str | None) -> None:
    publish(
        app,
        event(
            key,
            f"files.file{kind}",
            app.clock.now,
            [RECIPIENT],
            item,
            params={"fileName": f"Arquivo {item}"},
            group_key=group,
        ),
    )


def _android(app: NotificationsTestApp) -> list[Any]:
    return app.push.messages_for("token-android")


def test_segundo_aviso_do_grupo_substitui_o_cartao_sem_som_e_com_a_quantidade(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    _file(dispatch_app, "f-1", "Released", "file-1", "envio-1")
    dispatch_app.clock.advance(seconds=20)
    _file(dispatch_app, "f-2", "Rejected", "file-2", "envio-1")

    first, second = _android(dispatch_app)
    assert first.card_key == second.card_key
    assert first.with_sound is True
    assert (first.title, first.body) == (
        "Arquivo liberado",
        "Um arquivo que você enviou foi liberado.",
    )
    assert second.with_sound is False
    assert (second.title, second.body) == ("2 arquivos verificados", "1 liberado e 1 recusado.")
    # Itens diferentes: o toque abre a central com o grupo no topo, sem `itemId` (DEC-115, q2).
    assert second.data["screen"] == GROUPED_TARGET.screen
    assert second.data["groupId"] == second.card_key
    assert "itemId" not in second.data
    assert "notificationId" not in second.data


def test_grupos_diferentes_nao_se_juntam(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    _file(dispatch_app, "f-1", "Released", "file-1", "envio-1")
    _file(dispatch_app, "f-2", "Released", "file-2", "envio-2")
    _file(dispatch_app, "f-3", "Released", "file-3", None)

    messages = _android(dispatch_app)
    assert len({message.card_key for message in messages}) == 3
    assert all(message.with_sound for message in messages)
    assert all(message.title == "Arquivo liberado" for message in messages)


def test_eventos_do_mesmo_grupo_na_mesma_publicacao_viram_um_push(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)
    invitations = [
        event(
            f"conv-{n}",
            "users.invitationCancelled",
            dispatch_app.clock.now,
            [RECIPIENT],
            f"user-9{n}",
            params={"invitedEmail": f"p{n}@exemplo.com", "reason": "sector_inactivated"},
            actor_id=ACTOR,
            group_key="operacao-1",
        )
        for n in range(3)
    ]

    publish(dispatch_app, *invitations)

    [message] = _android(dispatch_app)
    assert (message.title, message.body) == (
        "3 convites cancelados",
        "Convites que você enviou foram cancelados.",
    )
    assert message.with_sound is True


def test_tipo_fora_da_central_usa_a_quantidade_do_modulo(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "c-1", TEST_CHAT_TYPE, dispatch_app.clock.now, [RECIPIENT], "conversa-1", actor_id=ACTOR
        ),
    )
    publish(
        dispatch_app,
        event(
            "c-2",
            TEST_CHAT_TYPE,
            dispatch_app.clock.now,
            [{"userId": RECIPIENT, "pendingCount": 4}],
            "conversa-1",
            actor_id=ACTOR,
        ),
    )

    first, second = _android(dispatch_app)
    assert first.card_key == second.card_key
    assert (first.body, first.with_sound) == ("Nova mensagem.", True)
    assert (second.title, second.body) == (ACTOR_NAME, "4 mensagens novas.")
    assert second.with_sound is False
    assert second.data["itemId"] == "conversa-1"


def test_chave_do_cartao_cabe_no_limite_do_iphone(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    _file(dispatch_app, "f-1", "Released", "file-1", "g" * 128)

    for message in dispatch_app.push.messages_for("token-iphone"):
        assert len(message.card_key.encode()) <= CARD_KEY_MAX_BYTES
        assert "g" * 10 not in message.card_key


def test_aviso_repetido_no_mesmo_item_sem_grupo_mantem_o_item(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    _file(dispatch_app, "f-1", "Rejected", "file-1", None)
    dispatch_app.clock.advance(minutes=1)
    _file(dispatch_app, "f-1:de-novo", "Rejected", "file-1", None)

    first, second = _android(dispatch_app)
    assert first.card_key == second.card_key
    assert second.data["itemId"] == "file-1"
    assert second.data["screen"] == "rejectedFile"
    assert second.with_sound is False
