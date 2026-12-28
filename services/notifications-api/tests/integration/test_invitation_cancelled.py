"""Aviso de convite cancelado, no servidor (SPEC-040, T076 e T077; historia 3).

Cenario 3.2: o push nao traz o e-mail de quem foi convidado, a propriedade nem o setor.
Cenario 3.3: na central, o resumo traz os tres e quem inativou. So o motivo
`sector_inactivated` tem texto decidido; os outros quatro sao da T088 (D19-E).
Cenario 3.4: varios convites da mesma operacao (`groupKey`) geram um push so, com a
quantidade, e um aviso por convite, numa publicacao ou em duas.
Cenario 3.5: quem convidou e foi inativado nao recebe aviso nem push.

O evento e o que o `users-api` vai publicar (D16): ate o #189, ele e montado aqui, com os
`params` do contrato.
"""

from __future__ import annotations

from typing import Any

from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import select
from stubs import user_token

from notifications_api.infrastructure.database import NotificationModel

pytestmark = requires_postgres

TYPE = "users.invitationCancelled"
INVITER = "user-3"
ACTOR = "user-7"
ACTOR_NAME = "Ana Souza"
LIST = "/api/v1/notifications"
OPERATION = "operacao-inativar-setor-1"


def _params(n: int = 0) -> dict[str, str]:
    return {
        "invitedEmail": f"marina.souza{n}@exemplo.com",
        "reason": "sector_inactivated",
        "propertyName": "Hotel Batel",
        "resourceName": "Recepção",
    }


def _invitation(app: NotificationsTestApp, n: int, **kw: Any) -> dict[str, Any]:
    return event(
        f"cancelamento-{n}",
        TYPE,
        app.clock.now,
        [kw.pop("recipient", INVITER)],
        f"user-9{n}",
        params=_params(n),
        actor_id=ACTOR,
        group_key=kw.pop("group_key", OPERATION),
    )


def _setup(app: NotificationsTestApp, inviter_status: str = "active") -> None:
    app.users.put(INVITER, status=inviter_status)
    app.users.put(ACTOR, name=ACTOR_NAME)
    register_device(app, INVITER, "aparelho-android", "token-android", "android")
    register_device(app, INVITER, "aparelho-iphone", "token-iphone", "ios")


def _center(app: NotificationsTestApp) -> list[dict[str, Any]]:
    response = app.client.get(LIST, headers=user_token(INVITER))
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def test_push_sem_email_propriedade_nem_setor(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(dispatch_app, _invitation(dispatch_app, 1))

    sent = dispatch_app.push.sent
    assert sorted(item.device.push_token for item in sent) == ["token-android", "token-iphone"]
    for item in sent:
        message = item.message
        assert (message.title, message.body) == (
            "Convite cancelado",
            "Um convite que você enviou foi cancelado.",
        )
        pushed = " ".join([message.title, message.body, *message.data.values()])
        for value in _params(1).values():
            assert value not in pushed
        assert ACTOR_NAME not in pushed


def test_resumo_na_central_com_convidado_destino_motivo_e_autor(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    publish(dispatch_app, _invitation(dispatch_app, 1))

    [item] = _center(dispatch_app)
    assert item["type"] == TYPE
    assert item["module"] == "users"
    assert item["title"] == "Convite cancelado"
    assert item["summary"] == (
        "O convite de marina.souza1@exemplo.com para Hotel Batel foi cancelado porque "
        "Ana Souza inativou o setor Recepção."
    )
    assert item["actor"] == {"id": ACTOR, "name": ACTOR_NAME}
    assert item["itemId"] == "user-91"
    assert item["isRead"] is False


def test_quem_convidou_e_foi_inativado_nao_recebe_nada(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app, inviter_status="inactive")

    publish(dispatch_app, _invitation(dispatch_app, 1))

    assert dispatch_app.push.sent == []
    with dispatch_app.session_factory() as session:
        assert list(session.scalars(select(NotificationModel))) == []


def test_quem_convidou_e_o_autor_nao_recebe_nada(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "cancelamento-proprio",
            TYPE,
            dispatch_app.clock.now,
            [INVITER],
            "user-91",
            params=_params(),
            actor_id=INVITER,
        ),
    )

    assert dispatch_app.push.sent == []
    assert _center(dispatch_app) == []


# Cenario 3.4: varios convites da mesma operacao


def test_tres_convites_numa_publicacao_geram_um_push_e_tres_avisos(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    publish(dispatch_app, *(_invitation(dispatch_app, n) for n in range(3)))

    for token in ("token-android", "token-iphone"):
        [message] = dispatch_app.push.messages_for(token)
        assert (message.title, message.body) == (
            "3 convites cancelados",
            "Convites que você enviou foram cancelados.",
        )
        assert message.with_sound is True
    items = _center(dispatch_app)
    assert sorted(item["itemId"] for item in items) == ["user-90", "user-91", "user-92"]


def test_tres_convites_em_duas_publicacoes_substituem_o_cartao_sem_novo_som(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    publish(dispatch_app, _invitation(dispatch_app, 0), _invitation(dispatch_app, 1))
    dispatch_app.clock.advance(seconds=30)
    publish(dispatch_app, _invitation(dispatch_app, 2))

    first, second = dispatch_app.push.messages_for("token-android")
    assert first.card_key == second.card_key
    assert (first.title, first.with_sound) == ("2 convites cancelados", True)
    assert (second.title, second.body) == (
        "3 convites cancelados",
        "Convites que você enviou foram cancelados.",
    )
    assert second.with_sound is False
    assert len(_center(dispatch_app)) == 3


def test_operacoes_diferentes_nao_se_juntam(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(dispatch_app, _invitation(dispatch_app, 0))
    publish(dispatch_app, _invitation(dispatch_app, 1, group_key="outra-operacao"))

    first, second = dispatch_app.push.messages_for("token-android")
    assert first.card_key != second.card_key
    assert first.title == second.title == "Convite cancelado"
    assert first.with_sound and second.with_sound
