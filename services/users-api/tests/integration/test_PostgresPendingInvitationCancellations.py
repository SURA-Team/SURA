"""Cancelamento em lote no PostgreSQL, com concorrencia real (SPEC-010, 2.1, 2.4 e 2.5).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. Cada lado
da concorrencia usa a propria conexao e a propria transacao.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest
from postgres_batch_support import PostgresBatch, migrated_batch, needs_postgres
from sqlalchemy import select, text, update

from users_api.application.errors import (
    InvitationChangedDuringCancellationError,
    TemporaryPasswordRevocationUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import InvitationEventType
from users_api.infrastructure.database import InvitationSendModel, UserModel

pytestmark = needs_postgres

TIMEOUT = 30


@pytest.fixture
def batch(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresBatch]:
    with migrated_batch(monkeypatch) as batch:
        for user_id in ("c-1", "c-2", "c-3"):
            batch.add(user_id)
        yield batch


@pytest.fixture
def pool() -> Iterator[ThreadPoolExecutor]:
    with ThreadPoolExecutor(max_workers=2) as pool:
        yield pool


def _wait_for_lock(batch: PostgresBatch, running: Future[int]) -> None:
    """Espera ate uma conexao do banco parar numa trava."""

    waiting = text(
        "SELECT count(*) FROM pg_stat_activity"
        " WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline:
        with batch.factory() as session:
            if session.scalar(waiting):
                return
        assert not running.done(), "O lote terminou sem esperar a trava."
        time.sleep(0.02)
    pytest.fail("O lote nao esperou a trava.")


def test_Cenario21e24_CancelaEGravaMotivoOrigemEChave(batch: PostgresBatch) -> None:
    assert batch.cancel() == 3

    assert set(batch.statuses().values()) == {"invitation_cancelled"}
    for record in batch.records():
        assert (record.operation_key, record.reason) == ("op-1", "sector_inactivated")
        assert (
            record.origin_operation,
            record.origin_resource_type,
            record.origin_resource_id,
        ) == ("inactivateSector", "sector", "sector-a")
        assert record.requested_by == "quem-inativou"
        assert record.revoked_at is not None
    events = batch.cancelled_events()
    assert [event.user_id for event in events] == ["c-1", "c-2", "c-3"]
    for event in events:
        assert event.details is not None
        assert event.details["reason"] == "sector_inactivated"
        assert event.details["operationKey"] == "op-1"
        assert event.details["origin"] == {
            "operation": "inactivateSector",
            "resourceType": "sector",
            "resourceId": "sector-a",
        }


def test_Cenario25_FalhaNaoMudaNadaEARetomadaNaoDuplica(batch: PostgresBatch) -> None:
    batch.revoker.failing = True
    with pytest.raises(TemporaryPasswordRevocationUnavailableError):
        batch.cancel()
    pending = [record.id for record in batch.records()]
    assert set(batch.statuses().values()) == {"invited"}
    batch.revoker.failing = False

    assert batch.cancel() == 3
    assert batch.cancel() == 3

    assert [record.id for record in batch.records()] == pending
    assert len(batch.cancelled_events()) == 3


def _accept(batch: PostgresBatch) -> None:
    with batch.factory.begin() as session:
        session.execute(
            update(UserModel).where(UserModel.id == "c-2").values(status="registration_pending")
        )


def _resend(batch: PostgresBatch) -> None:
    now = datetime.now(UTC)
    prepared = batch.repository.prepare_resend("c-2", "quem-convidou", now)
    batch.repository.complete(
        prepared.send_id, now, now + timedelta(hours=24), InvitationEventType.RESENT
    )


def _cancel_individually(batch: PostgresBatch) -> None:
    now = datetime.now(UTC)
    started = batch.repository.start_cancellation("c-2", "quem-convidou", now)
    batch.repository.confirm_cancellation(started.cancellation_id, now)


@pytest.mark.parametrize(
    ("change", "status", "keys"),
    [
        (_accept, "registration_pending", ["op-1", "op-1"]),
        (_cancel_individually, "invitation_cancelled", ["op-1", None, "op-1"]),
    ],
    ids=["aceito", "cancelado"],
)
def test_Cenario25_MudouEntreAsDuasTransacoesNaoContaNemMuda(
    batch: PostgresBatch,
    change: Callable[[PostgresBatch], None],
    status: str,
    keys: list[str | None],
) -> None:
    batch.revoker.before = lambda user_id: change(batch) if user_id == "c-2" else None

    assert batch.cancel() == 2

    assert batch.statuses() == {
        "c-1": "invitation_cancelled",
        "c-2": status,
        "c-3": "invitation_cancelled",
    }
    assert [record.operation_key for record in batch.records()] == keys
    assert [
        event.resource_id
        for event in batch.audit.events
        if event.action is AuditAction.INVITATION_CANCELLED
    ] == ["c-1", "c-3"]


def test_D26_ReenviadoEntreAsDuasTransacoesNaoMudaNadaEARepeticaoCancela(
    batch: PostgresBatch,
) -> None:
    pending = ["c-2"]

    def meanwhile(user_id: str) -> None:
        if user_id == "c-2" and pending:
            pending.clear()
            _resend(batch)

    batch.revoker.before = meanwhile

    with pytest.raises(InvitationChangedDuringCancellationError):
        batch.cancel()
    assert set(batch.statuses().values()) == {"invited"}

    assert batch.cancel() == 3
    assert set(batch.statuses().values()) == {"invitation_cancelled"}


def test_Cenario25_OAceiteAindaAbertoEEsperadoNaSegundaTransacao(
    batch: PostgresBatch, pool: ThreadPoolExecutor
) -> None:
    """O aceite trava o usuario antes da confirmacao do lote e so termina depois de ela
    comecar: o lote espera e ve a situacao nova."""

    revoked, accepting = Barrier(2), Barrier(2)

    def on_revoke(user_id: str) -> None:
        if user_id == "c-3":
            revoked.wait(TIMEOUT)
            accepting.wait(TIMEOUT)

    batch.revoker.before = on_revoke
    running = pool.submit(batch.cancel)
    revoked.wait(TIMEOUT)
    with batch.factory.begin() as session:
        session.execute(
            update(UserModel).where(UserModel.id == "c-2").values(status="registration_pending")
        )
        accepting.wait(TIMEOUT)
        _wait_for_lock(batch, running)

    assert running.result(TIMEOUT) == 2
    assert batch.statuses()["c-2"] == "registration_pending"
    assert [record.user_id for record in batch.records()] == ["c-1", "c-3"]


def test_Cenario23_OAceiteAindaAbertoEEsperadoNaPrimeiraTransacao(
    batch: PostgresBatch, pool: ThreadPoolExecutor
) -> None:
    with batch.factory.begin() as session:
        session.execute(
            update(UserModel).where(UserModel.id == "c-2").values(status="registration_pending")
        )
        running = pool.submit(batch.cancel)
        _wait_for_lock(batch, running)

    assert running.result(TIMEOUT) == 2
    assert {user_id for user_id, _ in batch.revoker.calls} == {"c-1", "c-3"}


def test_Cenario25_OReenvioQueTerminaNaConfirmacaoNaoTravaOLote(
    batch: PostgresBatch, pool: ThreadPoolExecutor
) -> None:
    """`complete` trava o envio e depois o usuario; o lote segue a mesma ordem."""

    batch.add("reenvio", open_send=True)
    revoked, completing = Barrier(2), Barrier(2)

    def on_revoke(user_id: str) -> None:
        if user_id == "reenvio":
            revoked.wait(TIMEOUT)
            completing.wait(TIMEOUT)

    batch.revoker.before = on_revoke
    running = pool.submit(batch.cancel)
    revoked.wait(TIMEOUT)
    now = datetime.now(UTC)
    with batch.factory.begin() as session:
        send = session.get(InvitationSendModel, "envio-reenvio", with_for_update=True)
        assert send is not None
        completing.wait(TIMEOUT)
        _wait_for_lock(batch, running)
        send.completed_at = now
        session.execute(
            update(UserModel).where(UserModel.id == "reenvio").values(invitation_sent_at=now)
        )

    # O reenvio concluido pede outra revogacao: nada muda ate a repeticao (D26).
    with pytest.raises(InvitationChangedDuringCancellationError):
        running.result(TIMEOUT)
    assert set(batch.statuses().values()) == {"invited"}


def test_D23_EnvioIncompletoEApagadoNaConclusao(batch: PostgresBatch) -> None:
    batch.add("reenvio", open_send=True)

    assert batch.cancel() == 4
    with batch.factory() as session:
        sends = set(session.scalars(select(InvitationSendModel.id)))
    assert sends == {"envio-c-1", "envio-c-2", "envio-c-3"}


def test_Cenario25_RepeticaoEnquantoAPrimeiraAindaRodaNaoDuplica(
    batch: PostgresBatch, pool: ThreadPoolExecutor
) -> None:
    """O timeout do org-api repete a chave com a primeira chamada ainda em andamento."""

    together = Barrier(2)

    def on_revoke(user_id: str) -> None:
        if user_id == "c-1":
            together.wait(TIMEOUT)

    batch.revoker.before = on_revoke

    results = [pool.submit(batch.cancel) for _ in range(2)]

    assert [result.result(TIMEOUT) for result in results] == [3, 3]
    assert len(batch.records()) == 3
    assert len(batch.cancelled_events()) == 3
    assert [event.action for event in batch.audit.events].count(
        AuditAction.INVITATION_CANCELLED
    ) == 3


def test_DuasOperacoesSimultaneasCancelamCadaConviteUmaVez(
    batch: PostgresBatch, pool: ThreadPoolExecutor
) -> None:
    results = [pool.submit(batch.cancel, key=key) for key in ("op-1", "op-2")]
    counts = [result.result(TIMEOUT) for result in results]

    assert sum(counts) == 3
    assert set(batch.statuses().values()) == {"invitation_cancelled"}
    assert len(batch.records()) == len(batch.cancelled_events()) == 3
