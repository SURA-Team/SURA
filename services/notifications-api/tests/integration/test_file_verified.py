"""Aviso de arquivo verificado, no servidor (SPEC-040, T090; cenarios 4.3 e 4.5).

Cenario 4.5: os avisos de um envio (`groupKey` = `uploadBatchId`), publicados conforme cada
verificacao termina, mantem um cartao so, que termina em "5 arquivos verificados / 4
liberados e 1 recusado.", com um som so, e a central ganha um aviso por arquivo. So
liberados ou so recusados mostram uma quantidade so.
Cenario 4.3: nenhum push traz o nome do arquivo.

O evento e o que o `files-api` vai publicar (D17): ate o #191, ele e montado aqui.
"""

from __future__ import annotations

import pytest
from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

pytestmark = requires_postgres

OWNER = "user-3"
LIST = "/api/v1/notifications"
BATCH = "envio-0f2c"


def _setup(app: NotificationsTestApp) -> None:
    app.users.put(OWNER)
    register_device(app, OWNER, "aparelho-android", "token-android", "android")
    register_device(app, OWNER, "aparelho-iphone", "token-iphone", "ios")


def _file_name(n: int) -> str:
    return f"Planta do quarto {n}.pdf"


def _publish(app: NotificationsTestApp, n: int, kind: str) -> None:
    publish(
        app,
        event(
            f"arquivo-{n}:{kind}",
            f"files.file{kind}",
            app.clock.now,
            [OWNER],
            f"file-{n}",
            params={"fileName": _file_name(n)},
            group_key=BATCH,
        ),
    )


def _publish_all(app: NotificationsTestApp, kinds: list[str]) -> None:
    # Cada verificacao termina num momento diferente (D7: o push nao espera a ultima).
    for n, kind in enumerate(kinds):
        _publish(app, n, kind)
        app.clock.advance(seconds=40)


def _all_pushed_text(app: NotificationsTestApp) -> list[str]:
    texts: list[str] = []
    for item in app.push.sent:
        texts.extend([item.message.title, item.message.body, *item.message.data.values()])
    return texts


def test_cinco_avisos_do_envio_terminam_num_cartao_com_as_quantidades(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    _publish_all(dispatch_app, ["Released", "Released", "Rejected", "Released", "Released"])

    for token in ("token-android", "token-iphone"):
        messages = dispatch_app.push.messages_for(token)
        assert len(messages) == 5
        assert len({message.card_key for message in messages}) == 1
        assert [message.with_sound for message in messages] == [True, False, False, False, False]
        last = messages[-1]
        assert (last.title, last.body) == ("5 arquivos verificados", "4 liberados e 1 recusado.")

    response = dispatch_app.client.get(LIST, headers=user_token(OWNER))
    items = response.json()["data"]["items"]
    assert sorted(item["itemId"] for item in items) == [f"file-{n}" for n in range(5)]
    assert {item["type"] for item in items} == {"files.fileReleased", "files.fileRejected"}


def test_nenhum_push_traz_o_nome_do_arquivo(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    _publish_all(dispatch_app, ["Released", "Rejected", "Released"])

    pushed = _all_pushed_text(dispatch_app)
    assert pushed
    for n in range(3):
        assert all(_file_name(n) not in text for text in pushed)
        assert all("Planta" not in text for text in pushed)


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("Released", ("3 arquivos verificados", "3 liberados.")),
        ("Rejected", ("3 arquivos verificados", "3 recusados.")),
    ],
)
def test_so_liberados_ou_so_recusados_mostram_uma_quantidade(
    dispatch_app: NotificationsTestApp, kind: str, expected: tuple[str, str]
) -> None:
    _setup(dispatch_app)

    _publish_all(dispatch_app, [kind, kind, kind])

    last = dispatch_app.push.messages_for("token-android")[-1]
    assert (last.title, last.body) == expected


def test_um_arquivo_so_usa_o_texto_do_tipo(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    _publish_all(dispatch_app, ["Rejected"])

    [message] = dispatch_app.push.messages_for("token-android")
    assert (message.title, message.body) == (
        "Arquivo recusado",
        "Um arquivo que você enviou foi recusado.",
    )
    assert message.data["screen"] == "rejectedFile"
    assert message.data["fileId"] == "file-0"
