"""Cancelamento em lote dos convites: falha, retomada e mudanca no meio do lote.

SPEC-010, cenario 2.5, D2, D5 e D23. A concorrencia com duas transacoes abertas e testada no
PostgreSQL (tests/integration/test_PostgresPendingInvitationCancellations.py).
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from batch_cancellation_support import PROPERTY_1, PROPERTY_INACTIVATED, Batch

from users_api.application.errors import (
    InvitationChangedDuringCancellationError,
    OperationKeyConflictError,
    TemporaryPasswordRevocationUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import CancellationOrigin, CancellationReason

OTHER_KEY = replace(PROPERTY_INACTIVATED, operation_key="op-2")


@pytest.fixture
def batch() -> Batch:
    batch = Batch()
    for user_id in ("c-1", "c-2", "c-3"):
        batch.add(user_id)
    return batch


def _fail(batch: Batch, *user_ids: str) -> None:
    batch.revoker.failing = set(user_ids)
    with pytest.raises(TemporaryPasswordRevocationUnavailableError):
        batch.cancel()
    batch.revoker.failing = set()


def test_Cenario25_FalhaDaAuthApiNaoMudaNenhumaSituacao(batch: Batch) -> None:
    _fail(batch, "c-2")

    assert set(batch.statuses().values()) == {"invited"}
    assert [record.revoked_at for record in batch.records()] == [None, None, None]
    assert batch.cancelled_events("c-1") == []
    assert batch.audited(AuditAction.INVITATION_CANCELLED) == []
    # A senha ja revogada continua revogada, e a falha tambem fica registrada.
    revocations = batch.audited(AuditAction.TEMPORARY_PASSWORD_REVOKED)
    assert [(item.resource_id, item.success) for item in revocations] == [
        ("c-1", True),
        ("c-2", False),
    ]


def test_Cenario25_ARepeticaoRetomaComAsMesmasChavesSemDuplicar(batch: Batch) -> None:
    _fail(batch, "c-2")
    before = {record.user_id: record.id for record in batch.records()}

    assert batch.cancel() == 3

    assert {record.user_id: record.id for record in batch.records()} == before
    assert batch.revoker.calls[-3:] == sorted(before.items())
    assert set(batch.statuses().values()) == {"invitation_cancelled"}
    assert [len(batch.cancelled_events(user_id)) for user_id in before] == [1, 1, 1]


def test_Cenario25_RespostaPerdidaARepeticaoDevolveOMesmoTotal(batch: Batch) -> None:
    assert batch.cancel() == 3
    calls = list(batch.revoker.calls)

    assert batch.cancel() == 3

    assert batch.revoker.calls == calls
    assert len(batch.records()) == 3
    assert len(batch.audited(AuditAction.INVITATION_CANCELLED)) == 3


def test_ARepeticaoSomaOConviteNovoDoAlcance(batch: Batch) -> None:
    batch.cancel()
    batch.add("c-4")

    assert batch.cancel() == 4


def test_ARepeticaoNaoAlcancaQuemFoiConvidadoDeNovo(batch: Batch) -> None:
    batch.cancel()
    batch.reinvite("c-1")

    assert batch.cancel() == 3
    assert batch.statuses()["c-1"] == "invited"


@pytest.mark.parametrize(
    "other",
    [
        replace(PROPERTY_INACTIVATED, reason=CancellationReason.SECTOR_INACTIVATED),
        replace(
            PROPERTY_INACTIVATED,
            origin=CancellationOrigin("inactivateSector", "property", "property-1"),
        ),
        replace(
            PROPERTY_INACTIVATED,
            origin=CancellationOrigin("inactivateProperty", "sector", "property-1"),
        ),
        replace(
            PROPERTY_INACTIVATED,
            origin=CancellationOrigin("inactivateProperty", "property", "property-2"),
        ),
    ],
    ids=["motivo", "operacao", "tipo-do-recurso", "recurso"],
)
@pytest.mark.parametrize("pending", [True, False], ids=["pendente", "concluido"])
def test_MesmaChaveComOutroMotivoOuOrigemERecusada(
    batch: Batch, other, pending: bool
) -> None:
    if pending:
        _fail(batch, "c-1")
    else:
        batch.cancel()
    statuses, calls = batch.statuses(), list(batch.revoker.calls)

    with pytest.raises(OperationKeyConflictError):
        batch.cancel(cancellation=other)

    assert batch.statuses() == statuses
    assert batch.revoker.calls == calls


def test_D23_EnvioIncompletoEApagadoSoNaConclusao(batch: Batch) -> None:
    batch.add("reenvio", open_send=True)
    _fail(batch, "reenvio")
    assert batch.send_ids("reenvio") == {"envio-reenvio", "aberto-reenvio"}

    assert batch.cancel() == 4
    assert batch.send_ids("reenvio") == {"envio-reenvio"}


@pytest.mark.parametrize("change", ["accept", "cancel_individually"])
@pytest.mark.parametrize("during", ["c-1", "c-2"], ids=["antes-da-revogacao", "na-revogacao"])
def test_ConviteQueMudaEntreOsPassosNaoContaNemMuda(
    batch: Batch, change: str, during: str
) -> None:
    """Aceito ou cancelado por quem convidou, antes ou durante a revogacao dele."""

    changed: list[str] = []

    def meanwhile(user_id: str) -> None:
        if user_id == during and not changed:
            getattr(batch, change)("c-2")
            changed.append(batch.statuses()["c-2"])

    batch.revoker.before = meanwhile

    assert batch.cancel() == 2

    assert batch.statuses() == {
        "c-1": "invitation_cancelled",
        "c-2": changed[0],
        "c-3": "invitation_cancelled",
    }
    # O registro da chave sai; o do cancelamento individual, sem chave, fica.
    assert [record.operation_key for record in batch.records("c-2")] == (
        [None] if change == "cancel_individually" else []
    )
    assert "c-2" not in {
        item.resource_id for item in batch.audited(AuditAction.INVITATION_CANCELLED)
    }
    # Mudou antes da revogacao dele: a senha e as sessoes novas nao sao derrubadas.
    revoked = {user_id for user_id, _ in batch.revoker.calls}
    assert ("c-2" in revoked) == (during == "c-2")


@pytest.mark.parametrize("during", ["c-1", "c-2"], ids=["antes-da-revogacao", "na-revogacao"])
def test_D26_ConviteReenviadoNoMeioDoLoteNaoMudaNadaEARepeticaoCancela(
    batch: Batch, during: str
) -> None:
    """Sem isso, o convite continuaria valido numa estrutura ja inativada."""

    pending = ["c-2"]

    def meanwhile(user_id: str) -> None:
        if user_id == during and pending:
            batch.resend(pending.pop())

    batch.revoker.before = meanwhile

    with pytest.raises(InvitationChangedDuringCancellationError):
        batch.cancel()

    assert set(batch.statuses().values()) == {"invited"}
    assert batch.audited(AuditAction.INVITATION_CANCELLED) == []
    [old] = batch.records("c-2")

    assert batch.cancel() == 3

    assert set(batch.statuses().values()) == {"invitation_cancelled"}
    [record] = batch.records("c-2")
    assert record.id != old.id
    assert ("c-2", record.id) in batch.revoker.calls


def test_D26_RegistroSubstituidoPorOutroLoteQueFalhouAindaECancelado(batch: Batch) -> None:
    """Duas operacoes alcancam o convite: a que conclui o cancela, mesmo que a outra falhe."""

    def other_fails(user_id: str) -> None:
        if user_id != "c-3":
            return
        batch.revoker.before = None
        batch.revoker.failing = {"c-2"}
        with pytest.raises(TemporaryPasswordRevocationUnavailableError):
            batch.cancel(cancellation=OTHER_KEY)
        batch.revoker.failing = set()

    batch.revoker.before = other_fails

    assert batch.cancel() == 3

    assert set(batch.statuses().values()) == {"invitation_cancelled"}
    assert {record.operation_key for record in batch.records()} == {"op-1"}
    assert all(record.revoked_at is not None for record in batch.records())
    assert [len(batch.cancelled_events(user)) for user in ("c-1", "c-2", "c-3")] == [1, 1, 1]
    assert batch.cancel(cancellation=OTHER_KEY) == 0


def test_ConviteAceitoDepoisDaFalhaNaoERetomado(batch: Batch) -> None:
    _fail(batch, "c-3")
    batch.accept("c-1")
    batch.revoker.calls.clear()

    assert batch.cancel() == 2

    assert batch.statuses()["c-1"] == "registration_pending"
    assert batch.records("c-1") == []
    assert {user_id for user_id, _ in batch.revoker.calls} == {"c-2", "c-3"}


def test_ConviteReenviadoDepoisDaFalhaERevogadoComChaveNova(batch: Batch) -> None:
    """A repeticao alcanca o convite ainda pendente, e a senha nova pede outra chave."""

    _fail(batch, "c-3")
    [old] = batch.records("c-1")
    batch.resend("c-1")

    assert batch.cancel() == 3

    [record] = batch.records("c-1")
    assert record.id != old.id
    assert batch.revoker.calls[-3] == ("c-1", record.id)


def test_CancelamentoPendenteDeOutraChaveESubstituido(batch: Batch) -> None:
    _fail(batch, "c-1")

    assert batch.cancel(PROPERTY_1, cancellation=OTHER_KEY) == 3

    assert {record.operation_key for record in batch.records()} == {"op-2"}
    # A chave substituida nao tem mais o que retomar.
    assert batch.cancel() == 0


def test_OCancelamentoIndividualSubstituiORegistroPendenteDoLote(batch: Batch) -> None:
    _fail(batch, "c-1")

    batch.cancel_individually("c-1")

    [record] = batch.records("c-1")
    assert record.operation_key is None
    assert batch.cancel() == 2
