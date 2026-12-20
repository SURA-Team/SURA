"""Alvos do cancelamento em lote no PostgreSQL (SPEC-010, cenarios 2.2 e 2.3).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from postgres_batch_support import PostgresBatch, migrated_batch, needs_postgres

from users_api.domain.invitation_target import InvitationTarget
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)

pytestmark = needs_postgres

# (id, situacao, propriedade, setor, cargo)
USERS = [
    ("c-1", "invited", "property-1", "sector-a", "job-title-a"),
    ("c-2", "invitation_expired", "property-1", "sector-b", "job-title-a"),
    ("c-3", "invited", "property-2", "sector-a", "job-title-b"),
    ("ativo", "active", "property-1", "sector-a", "job-title-a"),
    ("pendente", "registration_pending", "property-1", "sector-a", "job-title-a"),
    ("bloqueado", "blocked", "property-1", "sector-a", "job-title-a"),
    ("inativo", "inactive", "property-1", "sector-a", "job-title-a"),
    ("cancelado", "invitation_cancelled", "property-1", "sector-a", "job-title-a"),
]


@pytest.fixture
def batch(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresBatch]:
    with migrated_batch(monkeypatch) as batch:
        for user in USERS:
            batch.add(*user)
        yield batch


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        (InvitationTarget(property_ids=frozenset({"property-1"})), {"c-1", "c-2"}),
        (InvitationTarget(sector_id="sector-a"), {"c-1", "c-3"}),
        (InvitationTarget(job_title_id="job-title-a"), {"c-1", "c-2"}),
        (
            InvitationTarget(sector_id="sector-a", property_ids=frozenset({"property-2", "x"})),
            {"c-3"},
        ),
        (InvitationTarget(sector_id="sector-a", job_title_id="job-title-a"), {"c-1"}),
    ],
    ids=["propriedade", "setor", "cargo", "setor-nas-propriedades", "cargo-no-setor"],
)
def test_Cenario22e23_CancelaSoOsConvitesContadosNoAlvo(
    batch: PostgresBatch, target: InvitationTarget, expected: set[str]
) -> None:
    before = batch.statuses()
    [(_, pending)] = PostgresUserLinkRepository(batch.factory).count_by_targets([target])

    count = batch.cancel(target)

    # O numero informado antes da operacao e o dos convites cancelados (D3 e D4).
    assert count == pending == len(expected)
    assert batch.statuses() == before | {
        user_id: "invitation_cancelled" for user_id in expected
    }


def test_Cenario22_CemAlvosDeMilPropriedadesCabemNaConsulta(batch: PostgresBatch) -> None:
    """Sem os blocos, passaria do limite de 65.535 parametros do PostgreSQL."""

    properties = frozenset({"property-1", *(f"p-{index}" for index in range(999))})
    targets = [
        InvitationTarget(sector_id=f"s-{index}", property_ids=properties) for index in range(99)
    ]
    targets.append(InvitationTarget(sector_id="sector-a", property_ids=properties))

    assert batch.cancel(*targets) == 1
