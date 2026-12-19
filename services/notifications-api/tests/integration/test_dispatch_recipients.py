"""Quem recebe o aviso (SPEC-040, T034; cenarios 1.3 e 1.4; D5 e D9).

Cenario 1.3: o destinatario `inactive` nao ganha aviso nem push e perde os aparelhos; o
registro vencido e o removido nao recebem. Cenario 1.4: o autor entre os destinatarios e
descartado, e os outros recebem. O destinatario que o Servico de Usuarios nao conhece
tambem fica de fora.
"""

from __future__ import annotations

from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import select
from stubs import user_token

from notifications_api.infrastructure.database import (
    NotificationEventModel,
    NotificationModel,
    PushDeviceModel,
)

pytestmark = requires_postgres


def _publish_file(app: NotificationsTestApp, key: str, recipients: list[str], **kw: str) -> None:
    publish(
        app,
        event(
            key,
            "files.fileReleased",
            app.clock.now,
            recipients,
            "file-1",
            params={"fileName": "Planta"},
            **kw,
        ),
    )


def _recipients(app: NotificationsTestApp) -> list[str]:
    with app.session_factory() as session:
        return sorted(session.scalars(select(NotificationModel.recipient_id)))


def _device_owners(app: NotificationsTestApp) -> list[str]:
    with app.session_factory() as session:
        return sorted(session.scalars(select(PushDeviceModel.user_id)))


def test_inativado_nao_recebe_e_perde_os_aparelhos(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    dispatch_app.users.put("user-4", status="inactive")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")
    register_device(dispatch_app, "user-4", "aparelho-4a", "token-4a")
    register_device(dispatch_app, "user-4", "aparelho-4b", "token-4b", "ios")

    _publish_file(dispatch_app, "f-1", ["user-3", "user-4"])

    assert _recipients(dispatch_app) == ["user-3"]
    assert [item.device.push_token for item in dispatch_app.push.sent] == ["token-3"]
    assert _device_owners(dispatch_app) == ["user-3"]
    with dispatch_app.session_factory() as session:
        [stored] = session.scalars(select(NotificationEventModel))
    assert stored.processed_at is not None
    assert stored.payload is None


def test_outras_situacoes_recebem(dispatch_app: NotificationsTestApp) -> None:
    # So `inactive` deixa de receber; as outras situacoes seguem quem publicou (D5).
    dispatch_app.users.put("user-3", status="pending_first_access")

    _publish_file(dispatch_app, "f-1", ["user-3"])

    assert _recipients(dispatch_app) == ["user-3"]


def test_destinatario_desconhecido_e_descartado(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")

    _publish_file(dispatch_app, "f-1", ["user-3", "user-inexistente"])

    assert _recipients(dispatch_app) == ["user-3"]


def test_registro_vencido_nao_recebe(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-antigo", "token-antigo")
    dispatch_app.clock.advance(days=6)
    register_device(dispatch_app, "user-3", "aparelho-novo", "token-novo")
    dispatch_app.clock.advance(days=1, seconds=1)

    _publish_file(dispatch_app, "f-1", ["user-3"])

    assert [item.device.push_token for item in dispatch_app.push.sent] == ["token-novo"]
    # O aviso continua na central.
    assert _recipients(dispatch_app) == ["user-3"]


def test_registro_removido_nao_recebe(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")
    response = dispatch_app.client.post(
        "/api/v1/notifications/push-device/remove",
        json={"deviceIdentifier": "aparelho-3"},
        headers=user_token("user-3"),
    )
    assert response.status_code == 204

    _publish_file(dispatch_app, "f-1", ["user-3"])

    assert dispatch_app.push.sent == []
    assert _recipients(dispatch_app) == ["user-3"]


def test_autor_entre_os_destinatarios_e_descartado(dispatch_app: NotificationsTestApp) -> None:
    for user_id in ("user-3", "user-5", "user-7"):
        dispatch_app.users.put(user_id)
        register_device(dispatch_app, user_id, f"aparelho-{user_id}", f"token-{user_id}")

    publish(
        dispatch_app,
        event(
            "t-1",
            "tasks.testAssigned",
            dispatch_app.clock.now,
            ["user-3", "user-7", "user-5"],
            "task-1",
            params={"taskTitle": "Conferir o cofre"},
            actor_id="user-7",
        ),
    )

    assert _recipients(dispatch_app) == ["user-3", "user-5"]
    assert sorted(item.device.push_token for item in dispatch_app.push.sent) == [
        "token-user-3",
        "token-user-5",
    ]


def test_destinatario_repetido_recebe_um_aviso(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")

    _publish_file(dispatch_app, "f-1", ["user-3", "user-3"])

    assert _recipients(dispatch_app) == ["user-3"]
    assert len(dispatch_app.push.sent) == 1
