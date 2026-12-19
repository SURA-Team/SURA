"""Cancelamento em lote dos convites: alcance e registro (SPEC-010, cenarios 2.1 a 2.4)."""

from __future__ import annotations

import pytest
from batch_cancellation_support import PROPERTY_INACTIVATED, Batch

from users_api.domain.audit import AuditAction
from users_api.domain.invitation_target import InvitationTarget

# (id, propriedade, setor, cargo)
INVITED = [
    ("c-1", "property-1", "sector-a", "job-title-a"),
    ("c-2", "property-1", "sector-b", "job-title-a"),
    ("c-3", "property-2", "sector-a", "job-title-b"),
    ("c-4", "property-3", "sector-a", "job-title-a"),
]


@pytest.fixture
def batch() -> Batch:
    return Batch()


@pytest.mark.parametrize(
    ("targets", "expected"),
    [
        ([InvitationTarget(property_ids=frozenset({"property-1"}))], {"c-1", "c-2"}),
        ([InvitationTarget(sector_id="sector-a")], {"c-1", "c-3", "c-4"}),
        ([InvitationTarget(job_title_id="job-title-a")], {"c-1", "c-2", "c-4"}),
        (
            [
                InvitationTarget(
                    sector_id="sector-a", property_ids=frozenset({"property-1", "property-2"})
                )
            ],
            {"c-1", "c-3"},
        ),
        ([InvitationTarget(sector_id="sector-a", job_title_id="job-title-a")], {"c-1", "c-4"}),
        # Dois alvos: a uniao, com o convite dos dois contado uma vez.
        (
            [
                InvitationTarget(sector_id="sector-b"),
                InvitationTarget(property_ids=frozenset({"property-1"})),
            ],
            {"c-1", "c-2"},
        ),
        ([InvitationTarget(sector_id="desconhecido")], set()),
    ],
    ids=[
        "propriedade",
        "setor",
        "cargo",
        "setor-nas-propriedades",
        "cargo-no-setor",
        "uniao",
        "nenhum",
    ],
)
def test_Cenario22_CadaAlvoCancelaSoOsConvitesDele(
    batch: Batch, targets: list[InvitationTarget], expected: set[str]
) -> None:
    for user_id, *link in INVITED:
        batch.add(user_id, "invited", *link)

    count = batch.cancel(*targets)

    cancelled = {
        user_id for user_id, status in batch.statuses().items() if status == "invitation_cancelled"
    }
    assert cancelled == expected
    assert count == len(expected)
    assert {user_id for user_id, _ in batch.revoker.calls} == expected


def test_Cenario22_ConviteExpiradoTambemECancelado(batch: Batch) -> None:
    batch.add("expirado", "invitation_expired")

    assert batch.cancel() == 1
    assert batch.statuses() == {"expirado": "invitation_cancelled"}


def test_Cenario23_OutrasSituacoesNaoMudamNemContam(batch: Batch) -> None:
    others = {
        "ativo": "active",
        "pendente": "registration_pending",
        "bloqueado": "blocked",
        "inativo": "inactive",
        "cancelado": "invitation_cancelled",
    }
    for user_id, status in others.items():
        batch.add(user_id, status)

    assert batch.cancel() == 0
    assert batch.statuses() == others
    assert batch.revoker.calls == []
    assert batch.records() == []
    assert batch.audit.events == []


def test_Cenario21_RegistroGuardaChaveMotivoOrigemEAutor(batch: Batch) -> None:
    batch.add("c-1")

    batch.cancel()

    [record] = batch.records()
    assert (record.operation_key, record.reason) == ("op-1", "property_inactivated")
    assert (
        record.origin_operation,
        record.origin_resource_type,
        record.origin_resource_id,
    ) == ("inactivateProperty", "property", "property-1")
    assert record.requested_by == "quem-inativou"
    assert record.revoked_at is not None
    # O `id` do registro e a `Idempotency-Key` da revogacao.
    assert batch.revoker.calls == [("c-1", record.id)]


def test_Cenario21_ASituacaoSoMudaDepoisDeTodasAsRevogacoes(batch: Batch) -> None:
    batch.add("c-1")
    batch.add("c-2")
    seen: list[set[str]] = []
    batch.revoker.before = lambda _: seen.append(set(batch.statuses().values()))

    assert batch.cancel() == 2
    assert seen == [{"invited"}, {"invited"}]


def test_Cenario24_EventoEAuditoriaTrazemMotivoOrigemEChave(batch: Batch) -> None:
    batch.add("c-1")

    batch.cancel()

    [record] = batch.records()
    details = {
        "reason": "property_inactivated",
        "origin": {
            "operation": "inactivateProperty",
            "resourceType": "property",
            "resourceId": "property-1",
        },
        "operationKey": "op-1",
    }
    assert PROPERTY_INACTIVATED.details() == details
    [event] = batch.cancelled_events("c-1")
    assert event.details == {"cancellationId": record.id, **details}
    assert event.actor_id == "quem-inativou"

    assert [item.action for item in batch.audit.events] == [
        AuditAction.TEMPORARY_PASSWORD_REVOKED,
        AuditAction.INVITATION_CANCELLED,
    ]
    for item in batch.audit.events:
        assert item.metadata == {"cancellationId": record.id, **details}
        assert (item.resource_id, item.user_id) == ("c-1", "quem-inativou")
        assert (item.correlation_id, item.success) == ("corr-1", True)
        # So identificadores: nenhum e-mail ou nome.
        assert "@" not in str(item)
