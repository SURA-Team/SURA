"""Grupo, chave do cartao e montagem do push (SPEC-040, T036; cenario 1.6; D7).

- a chave do grupo e o `groupKey` ou, sem ele, o tipo com o item;
- a chave do cartao e a mesma no grupo, diferente entre grupos e cabe nos 64 bytes do
  `apns-collapse-id`;
- o som toca so no primeiro push do grupo, e a quantidade aparece a partir do segundo;
- itens diferentes no grupo vao ao destino do push agrupado, sem `itemId` (D19-B).
"""

from __future__ import annotations

from types import MappingProxyType

import pytest
from stubs import TEST_CATALOG, TEST_CHAT_TYPE

from notifications_api.domain.catalog import (
    CATALOG,
    GROUPED_TARGET,
    SOUND_ALWAYS,
    CatalogEntry,
    GroupContext,
    PushText,
)
from notifications_api.domain.notification import (
    CARD_KEY_MAX_BYTES,
    card_key_for,
    group_key_for,
)
from notifications_api.domain.push import GroupState, PushDevice, build_push_message

FILE = CATALOG.get("files.fileReleased")
PARAMS = MappingProxyType({"fileName": "Planta"})


def _message(entry: CatalogEntry, group: GroupState, notification_id: str | None = "n-1"):
    return build_push_message(
        entry=entry,
        params=PARAMS if entry is FILE else {},
        actor_name=None,
        item_id="file-1",
        target=entry.target("file-1", {}),
        grouped_target=GROUPED_TARGET,
        group=group,
        card_key=card_key_for(entry.module, "envio-1"),
        notification_id=notification_id,
    )


def test_chave_do_grupo_e_o_group_key_ou_o_tipo_com_o_item() -> None:
    assert group_key_for("files.fileReleased", "file-1", "envio-1") == "envio-1"
    assert group_key_for("files.fileReleased", "file-1", None) == "files.fileReleased:file-1"


def test_chave_do_cartao_e_estavel_e_cabe_no_iphone() -> None:
    key = card_key_for("files", "envio-1")

    assert key == card_key_for("files", "envio-1")
    assert key != card_key_for("files", "envio-2")
    assert key != card_key_for("users", "envio-1")
    assert len(card_key_for("files", "x" * 160).encode()) == CARD_KEY_MAX_BYTES
    assert "envio" not in key


def test_primeiro_push_do_grupo_toca_e_traz_o_aviso() -> None:
    message = _message(FILE, GroupState(count=1, count_by_type={FILE.type: 1}, new=1))

    assert (message.title, message.body) == (
        "Arquivo liberado",
        "Um arquivo que você enviou foi liberado.",
    )
    assert message.with_sound is True
    assert message.data == {
        "type": "files.fileReleased",
        "module": "files",
        "notificationId": "n-1",
        "itemId": "file-1",
        "screen": "file",
        "fileId": "file-1",
    }


def test_segundo_push_do_grupo_tem_a_quantidade_e_nao_toca() -> None:
    group = GroupState(
        count=5,
        count_by_type={"files.fileReleased": 4, "files.fileRejected": 1},
        new=1,
        distinct_items=5,
    )

    message = _message(FILE, group)

    assert (message.title, message.body) == ("5 arquivos verificados", "4 liberados e 1 recusado.")
    assert message.with_sound is False
    assert "notificationId" not in message.data
    assert "itemId" not in message.data
    assert message.data["screen"] == GROUPED_TARGET.screen


@pytest.mark.parametrize(
    ("released", "rejected", "body"),
    [(3, 0, "3 liberados."), (0, 2, "2 recusados.")],
)
def test_so_liberados_ou_so_recusados_mostram_uma_quantidade(
    released: int, rejected: int, body: str
) -> None:
    group = GroupState(
        count=released + rejected,
        count_by_type={"files.fileReleased": released, "files.fileRejected": rejected},
        new=1,
        distinct_items=released + rejected,
    )

    assert _message(FILE, group).body == body


def test_varios_avisos_novos_de_uma_vez_sao_o_primeiro_push() -> None:
    group = GroupState(count=3, count_by_type={FILE.type: 3}, new=3, distinct_items=3)

    assert _message(FILE, group).with_sound is True


def test_grupo_de_um_item_so_mantem_o_destino_do_item() -> None:
    group = GroupState(count=2, count_by_type={FILE.type: 2}, new=1, distinct_items=1)

    message = _message(FILE, group)

    assert message.data["itemId"] == "file-1"
    assert message.data["screen"] == "file"


def test_tipo_com_som_sempre_toca_no_grupo() -> None:
    chat = TEST_CATALOG.get(TEST_CHAT_TYPE)
    always = CatalogEntry(
        type="chat.testAlways",
        module="chat",
        in_center=False,
        title=chat.title,
        summary=chat.summary,
        push=chat.push,
        push_grouped=chat.push_grouped,
        target=chat.target,
        sound=SOUND_ALWAYS,
    )

    message = _message(always, GroupState(count=4, count_by_type={always.type: 4}, new=1))

    assert message.with_sound is True
    assert message.body == "4 mensagens novas."


def test_texto_agrupado_recebe_os_params_que_o_push_le() -> None:
    # SPEC-028, D8: o grupo de mensagens mostra o nome da conversa no titulo; so os
    # `params` de `push_params` chegam ao texto agrupado.
    captured = {}

    def grouped(context: GroupContext) -> PushText:
        captured.update(context.params)
        return PushText(context.params.get("conversationName", "?"), f"{context.count}")

    chat = TEST_CATALOG.get(TEST_CHAT_TYPE)
    entry = CatalogEntry(
        type="chat.testGrouped",
        module="chat",
        in_center=False,
        title=chat.title,
        summary=chat.summary,
        push=chat.push,
        push_grouped=grouped,
        target=chat.target,
        optional_params=frozenset({"conversationName", "outro"}),
        push_params=frozenset({"conversationName"}),
    )

    message = build_push_message(
        entry=entry,
        params={"conversationName": "Recepção", "outro": "SEGREDO"},
        actor_name="Ana",
        item_id="conversa-1",
        target=entry.target("conversa-1", {}),
        grouped_target=GROUPED_TARGET,
        group=GroupState(count=3, count_by_type={entry.type: 3}, new=1),
        card_key=card_key_for("chat", "conversa-1"),
        notification_id=None,
    )

    assert (message.title, message.body) == ("Recepção", "3")
    assert captured == {"conversationName": "Recepção"}


def test_resumo_do_token_nao_e_o_token() -> None:
    device = PushDevice(id="d-1", platform="android", push_token="token-muito-secreto")

    assert len(device.token_ref) == 12
    assert device.token_ref not in "token-muito-secreto"
