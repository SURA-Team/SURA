"""Corridas entre a inativacao (`syncChatMember`) e outras mudancas de participacao.

Testes de regressao da revisao do PR SURA#159 (FR-010b e FR-011), a partir da reproducao
do QA:

- bloqueio 1: a inativacao escolhia o sucessor do dono sem a trava da conversa, e o grupo
  podia ficar sem dono;
- bloqueio 2: a criacao e a adicao conferiam no Servico de Usuarios, antes da transacao,
  que o colega estava ativo, e nao conferiam de novo dentro dela; o inativado podia ficar
  para sempre no grupo.

A ordem dos eventos e forcada, sem depender de tempo: uma das operacoes pausa num ponto
escolhido, a outra roda em outra thread, e o teste espera ate ela estar parada na trava
do PostgreSQL (`pg_stat_activity`) antes de soltar a primeira.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

from chat_api.application import group_and_channel_service, member_sync_service
from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"
ESPERA = 10


def _vigentes(chat_app: ChatTestApp, conversation_id: str) -> dict[str, str]:
    with chat_app.session_factory() as session:
        rows = session.execute(
            text(
                "SELECT user_id, role FROM conversation_participants"
                " WHERE conversation_id = :id AND left_at IS NULL"
            ),
            {"id": conversation_id},
        ).all()
    return {row[0]: row[1] for row in rows}


def _grupos(chat_app: ChatTestApp) -> int:
    with chat_app.session_factory() as session:
        return session.execute(
            text("SELECT count(*) FROM conversations WHERE type = 'group'")
        ).scalar_one()


def _inativar(chat_app: ChatTestApp, user_id: str) -> None:
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        user_id, MemberState(MemberStatus.INACTIVE, None, datetime.now(UTC)), None
    )


def _criar_grupo(chat_app: ChatTestApp, dono: str, colegas: list[str]) -> str:
    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": colegas},
        headers=token(dono),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _reconciliar(chat_app: ChatTestApp) -> None:
    unit_of_work = PostgresUnitOfWork(chat_app.session_factory)
    MemberReconciliation(chat_app.users, unit_of_work, MemberSyncService(unit_of_work)).run_pass(
        "corr-revisao"
    )


def _esperar_alguem_na_trava(chat_app: ChatTestApp) -> None:
    """Espera ate outra sessao estar parada numa trava consultiva do PostgreSQL."""

    limite = time.monotonic() + ESPERA
    while time.monotonic() < limite:
        with chat_app.session_factory() as session:
            esperando = session.execute(
                text(
                    "SELECT count(*) FROM pg_stat_activity"
                    " WHERE datname = current_database()"
                    " AND wait_event_type = 'Lock' AND wait_event = 'advisory'"
                )
            ).scalar_one()
        if esperando:
            return
        time.sleep(0.01)
    raise AssertionError("nenhuma operacao chegou a esperar a trava")


class Pausa:
    """Pausa a primeira chamada de `funcao` no modulo, depois que ela devolve."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, modulo: object, funcao: str) -> None:
        self.chegou = threading.Event()
        self.soltar = threading.Event()
        self.resultados: list[object] = []
        original: Callable[..., object] = getattr(modulo, funcao)

        def pausar(*args: object, **kwargs: object) -> object:
            resultado = original(*args, **kwargs)
            primeira = not self.resultados
            self.resultados.append(resultado)
            if primeira:
                self.chegou.set()
                assert self.soltar.wait(ESPERA), "a pausa nao foi solta"
            return resultado

        monkeypatch.setattr(modulo, funcao, pausar)


@contextmanager
def _em_paralelo() -> Iterator[ThreadPoolExecutor]:
    with ThreadPoolExecutor(max_workers=2) as pool:
        yield pool


# Bloqueio 1: grupo sem dono (FR-010b)


def test_inativacao_do_dono_e_saida_do_sucessor_ao_mesmo_tempo(
    chat_app: ChatTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    for user_id in ("dono", "u-b", "u-c"):
        chat_app.users.put(user_id, "active")
    group_id = _criar_grupo(chat_app, "dono", ["u-b", "u-c"])
    pausa = Pausa(monkeypatch, member_sync_service, "successor_on_inactivation")

    with _em_paralelo() as pool:
        inativacao = pool.submit(_inativar, chat_app, "dono")
        try:
            assert pausa.chegou.wait(ESPERA), "a inativacao nao chegou a escolher o sucessor"
            assert pausa.resultados == ["u-b"]
            # Com a inativacao pausada, o sucessor escolhido pede para sair: espera a trava.
            saida = pool.submit(
                chat_app.client.post, f"{BASE}/{group_id}/leave", headers=token("u-b")
            )
            _esperar_alguem_na_trava(chat_app)
        finally:
            pausa.soltar.set()
        inativacao.result(timeout=ESPERA)
        resposta = saida.result(timeout=ESPERA)

    # A saida esperou a promocao: u-b ja e dono e precisa indicar o proximo.
    assert resposta.status_code == 409, resposta.text
    assert resposta.json()["error"]["code"] == "CONVERSATION_OWNER_SUCCESSOR_REQUIRED"
    assert _vigentes(chat_app, group_id) == {"u-b": "owner", "u-c": "member"}


def test_inativacao_do_dono_e_do_sucessor_ao_mesmo_tempo(
    chat_app: ChatTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    for user_id in ("dono", "u-b", "u-c"):
        chat_app.users.put(user_id, "active")
    group_id = _criar_grupo(chat_app, "dono", ["u-b", "u-c"])
    pausa = Pausa(monkeypatch, member_sync_service, "successor_on_inactivation")

    with _em_paralelo() as pool:
        inativar_dono = pool.submit(_inativar, chat_app, "dono")
        try:
            assert pausa.chegou.wait(ESPERA), "a inativacao nao chegou a escolher o sucessor"
            assert pausa.resultados == ["u-b"]
            # u-b e lido como participante comum antes da trava; depois dela, ja e o dono.
            inativar_sucessor = pool.submit(_inativar, chat_app, "u-b")
            _esperar_alguem_na_trava(chat_app)
        finally:
            pausa.soltar.set()
        inativar_dono.result(timeout=ESPERA)
        inativar_sucessor.result(timeout=ESPERA)

    assert _vigentes(chat_app, group_id) == {"u-c": "owner"}


def test_dono_sai_indicando_quem_esta_sendo_inativado(
    chat_app: ChatTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    for user_id in ("dono", "u-b", "u-c"):
        chat_app.users.put(user_id, "active")
    group_id = _criar_grupo(chat_app, "dono", ["u-b", "u-c"])
    pausa = Pausa(monkeypatch, group_and_channel_service, "successor_on_leave")

    with _em_paralelo() as pool:
        saida = pool.submit(
            chat_app.client.post,
            f"{BASE}/{group_id}/leave",
            json={"newOwnerId": "u-b"},
            headers=token("dono"),
        )
        try:
            assert pausa.chegou.wait(ESPERA), "a saida nao chegou a conferir o sucessor"
            inativacao = pool.submit(_inativar, chat_app, "u-b")
            _esperar_alguem_na_trava(chat_app)
        finally:
            pausa.soltar.set()
        resposta = saida.result(timeout=ESPERA)
        inativacao.result(timeout=ESPERA)

    assert resposta.status_code == 204, resposta.text
    # u-b virou dono com a saida e, inativado em seguida, passou o grupo a u-c.
    assert _vigentes(chat_app, group_id) == {"u-c": "owner"}


# Bloqueio 2: inativado preso no grupo (FR-011)


def _inativar_logo_depois_da_consulta(chat_app: ChatTestApp, alvo: str) -> list[str]:
    """Na primeira consulta que incluir `alvo`, aplica a inativacao dele e devolve a
    resposta antiga, em que ele ainda estava ativo."""

    original = chat_app.users.lookup
    aplicado: list[str] = []

    def consultar(ids, correlation_id):  # type: ignore[no-untyped-def]
        resposta = original(ids, correlation_id)
        if alvo in ids and not aplicado:
            aplicado.append(alvo)
            chat_app.users.put(alvo, "inactive")
            _inativar(chat_app, alvo)
        return resposta

    chat_app.users.lookup = consultar  # type: ignore[method-assign]
    return aplicado


def test_adicao_e_inativacao_do_colega_ao_mesmo_tempo(chat_app: ChatTestApp) -> None:
    for user_id in ("dono", "u-y", "u-x"):
        chat_app.users.put(user_id, "active")
    group_id = _criar_grupo(chat_app, "dono", ["u-y"])
    aplicado = _inativar_logo_depois_da_consulta(chat_app, "u-x")

    adicao = chat_app.client.post(
        f"{BASE}/{group_id}/participants", json={"userIds": ["u-x"]}, headers=token("dono")
    )

    assert aplicado == ["u-x"]
    assert adicao.status_code == 409, adicao.text
    assert adicao.json()["error"]["code"] == "CONVERSATION_USER_UNAVAILABLE"
    assert adicao.json()["error"]["details"] == {"unavailableUserIds": ["u-x"]}
    _reconciliar(chat_app)
    assert _vigentes(chat_app, group_id) == {"dono": "owner", "u-y": "member"}


def test_criacao_e_inativacao_do_colega_ao_mesmo_tempo(chat_app: ChatTestApp) -> None:
    for user_id in ("dono", "u-y", "u-x"):
        chat_app.users.put(user_id, "active")
    aplicado = _inativar_logo_depois_da_consulta(chat_app, "u-x")

    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": ["u-y", "u-x"]},
        headers=token("dono"),
    )

    assert aplicado == ["u-x"]
    assert response.status_code == 409, response.text
    assert response.json()["error"]["details"] == {"unavailableUserIds": ["u-x"]}
    assert _grupos(chat_app) == 0


def test_criacao_de_canal_e_inativacao_do_colega_ao_mesmo_tempo(chat_app: ChatTestApp) -> None:
    for user_id in ("dono", "u-y", "u-x"):
        chat_app.users.put(user_id, "active")
    aplicado = _inativar_logo_depois_da_consulta(chat_app, "u-x")

    response = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "Avisos", "participantIds": ["u-y", "u-x"], "publisherIds": ["u-x"]},
        headers=token("dono", "chat.channels.create"),
    )

    assert aplicado == ["u-x"]
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "CONVERSATION_USER_UNAVAILABLE"
    assert response.json()["error"]["details"] == {"unavailableUserIds": ["u-x"]}
    with chat_app.session_factory() as session:
        canais = session.execute(
            text("SELECT count(*) FROM conversations WHERE channel_kind = 'manual'")
        ).scalar_one()
    assert canais == 0


def test_criacao_e_inativacao_de_quem_cria_ao_mesmo_tempo(chat_app: ChatTestApp) -> None:
    for user_id in ("dono", "u-y"):
        chat_app.users.put(user_id, "active")
    aplicado = _inativar_logo_depois_da_consulta(chat_app, "dono")

    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": ["u-y"]},
        headers=token("dono"),
    )

    assert aplicado == ["dono"]
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"
    assert _grupos(chat_app) == 0


def test_inativacao_espera_a_adicao_ja_conferida(
    chat_app: ChatTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ordem inversa: a adicao ja conferiu `chat_members` quando a inativacao chega.

    A inativacao espera a trava do colaborador, ve a participacao nova e tira o colega.
    """

    for user_id in ("dono", "u-y", "u-x"):
        chat_app.users.put(user_id, "active")
    group_id = _criar_grupo(chat_app, "dono", ["u-y"])
    pausa = Pausa(monkeypatch, group_and_channel_service, "_lock_members_and_require_active")

    with _em_paralelo() as pool:
        adicao = pool.submit(
            chat_app.client.post,
            f"{BASE}/{group_id}/participants",
            json={"userIds": ["u-x"]},
            headers=token("dono"),
        )
        try:
            assert pausa.chegou.wait(ESPERA), "a adicao nao chegou a conferir os colegas"
            chat_app.users.put("u-x", "inactive")
            inativacao = pool.submit(_inativar, chat_app, "u-x")
            _esperar_alguem_na_trava(chat_app)
        finally:
            pausa.soltar.set()
        resposta = adicao.result(timeout=ESPERA)
        inativacao.result(timeout=ESPERA)

    assert resposta.status_code == 204, resposta.text
    assert _vigentes(chat_app, group_id) == {"dono": "owner", "u-y": "member"}
