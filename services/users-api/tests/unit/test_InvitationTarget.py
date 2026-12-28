"""Alvo de contagem e de cancelamento de convites (SPEC-010, D3 e D4)."""

from __future__ import annotations

from typing import Any

import pytest

from users_api.domain.invitation_target import MAX_TARGET_PROPERTY_IDS, InvitationTarget
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds

LINK = OfficialLinkIds("property-1", "sector-1", "job-title-1")
PENDING = {UserStatus.INVITED, UserStatus.INVITATION_EXPIRED}
COLLABORATORS = {UserStatus.ACTIVE, UserStatus.REGISTRATION_PENDING, UserStatus.BLOCKED}


def test_AlvoSemCampoERecusado() -> None:
    with pytest.raises(ValueError):
        InvitationTarget()


def test_PropriedadesDeUmaAMil() -> None:
    limit = frozenset(f"p-{index}" for index in range(MAX_TARGET_PROPERTY_IDS))

    assert MAX_TARGET_PROPERTY_IDS == 1000
    assert InvitationTarget(property_ids=limit).property_ids == limit
    for invalid in (frozenset(), limit | {"p-a-mais"}):
        with pytest.raises(ValueError):
            InvitationTarget(property_ids=invalid, sector_id="sector-1")


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"property_ids": frozenset({"property-1", "property-2"})}, True),
        ({"property_ids": frozenset({"property-2"})}, False),
        ({"sector_id": "sector-1"}, True),
        ({"sector_id": "sector-2"}, False),
        ({"job_title_id": "job-title-1"}, True),
        ({"job_title_id": "job-title-2"}, False),
        ({"sector_id": "sector-1", "property_ids": frozenset({"property-1"})}, True),
        ({"sector_id": "sector-1", "property_ids": frozenset({"property-2"})}, False),
        ({"sector_id": "sector-1", "job_title_id": "job-title-1"}, True),
        ({"sector_id": "sector-2", "job_title_id": "job-title-1"}, False),
    ],
)
def test_OVinculoPrecisaCorresponderATodosOsCamposInformados(
    fields: dict[str, Any], expected: bool
) -> None:
    assert InvitationTarget(**fields).matches(LINK) is expected


@pytest.mark.parametrize("status", list(UserStatus))
def test_ConvitesEColaboradoresPelaSituacao(status: UserStatus) -> None:
    target = InvitationTarget(sector_id="sector-1")

    assert target.covers_invitation(status, LINK) is (status in PENDING)
    assert target.covers_collaborator(status, LINK) is (status in COLLABORATORS)


@pytest.mark.parametrize("status", list(UserStatus))
def test_VinculoForaDoAlvoNuncaEntra(status: UserStatus) -> None:
    target = InvitationTarget(sector_id="sector-2")

    assert not target.covers_invitation(status, LINK)
    assert not target.covers_collaborator(status, LINK)
