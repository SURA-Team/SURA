"""Limite de 3 fixadas sob a trava da conversa (SPEC-034, T019; cenario 1.7, N2; R3).

Duas fixacoes ao mesmo tempo, com 2 vigentes, deixam passar so uma; a fixada vencida nao
conta e sai da tabela na proxima fixacao; fixar de novo nao ocupa vaga. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import (
    assert_error,
    expire_pin,
    pin,
    pinned_ids,
    pinned_rows,
    send,
    unpin,
)
from chat_realtime import create_group
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group_with_messages(chat_app: ChatTestApp, engine: Engine, count: int) -> tuple[str, list]:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2")
    return group_id, [send(chat_app, group_id, "u-2")["id"] for _ in range(count)]


def test_duas_fixacoes_concorrentes_com_duas_vigentes_deixam_passar_uma(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 4)
    for message_id in ids[:2]:
        assert pin(chat_app, group_id, message_id, "dono").status_code == 200

    for _ in range(3):
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(
                pool.map(lambda message_id: pin(chat_app, group_id, message_id, "dono"), ids[2:])
            )
        statuses = sorted(response.status_code for response in responses)
        assert statuses == [200, 409]
        [refused] = [response for response in responses if response.status_code == 409]
        assert_error(refused, 409, "PINNED_MESSAGES_LIMIT_REACHED")
        assert pinned_rows(clean_engine) == 3
        # Volta a duas vigentes para repetir a corrida.
        [accepted] = [response for response in responses if response.status_code == 200]
        winner = next(
            item["message"]["id"]
            for item in accepted.json()["data"]["items"]
            if item["message"]["id"] in ids[2:]
        )
        assert unpin(chat_app, group_id, winner, "dono").status_code == 204


def test_fixada_vencida_nao_conta_e_sai_na_proxima_fixacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 4)
    for message_id in ids[:3]:
        assert pin(chat_app, group_id, message_id, "dono").status_code == 200
    expire_pin(clean_engine, ids[0])

    # A vencida segue na tabela ate a proxima fixacao, sem aparecer na leitura.
    assert pinned_rows(clean_engine) == 3
    assert ids[0] not in pinned_ids(chat_app, group_id, "u-2")

    assert pin(chat_app, group_id, ids[3], "dono").status_code == 200

    assert pinned_rows(clean_engine) == 3
    assert set(pinned_ids(chat_app, group_id, "u-2")) == {ids[1], ids[2], ids[3]}


def test_fixar_de_novo_com_tres_vigentes_nao_ocupa_vaga(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 3)
    for message_id in ids:
        assert pin(chat_app, group_id, message_id, "dono").status_code == 200

    with ThreadPoolExecutor(max_workers=3) as pool:
        responses = list(
            pool.map(
                lambda message_id: pin(chat_app, group_id, message_id, "dono", duration="always"),
                ids,
            )
        )

    assert [response.status_code for response in responses] == [200, 200, 200]
    assert pinned_rows(clean_engine) == 3
