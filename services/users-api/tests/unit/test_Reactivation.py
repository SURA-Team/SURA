"""Dominio da reativacao de usuario (SPEC-016, research D2, ADR-056)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from users_api.domain.reactivation import (
    REACTIVATABLE_STATUSES,
    ReactivationRequest,
    is_expired,
    is_reactivatable,
    status_after_reactivation,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds

NOW = datetime(2026, 12, 13, 14, 0, tzinfo=UTC)
LINK = OfficialLinkIds("property-2", "sector-governanca", "jt-camareira")


@pytest.mark.parametrize("status", list(UserStatus))
def test_SoOInativoEReativavel(status: UserStatus) -> None:
    """Cenario 2.1: qualquer outra situacao e recusada."""

    assert is_reactivatable(status.value) is (status is UserStatus.INACTIVE)
    assert REACTIVATABLE_STATUSES == {UserStatus.INACTIVE}


def test_SemOAutocadastroConcluidoVoltaComOCadastroPendente() -> None:
    """Cenarios 1.1 e 1.5 (ADR-056, item 2, revisao de 2026-12-14)."""

    assert status_after_reactivation(registration_completed=True) is UserStatus.ACTIVE
    assert (
        status_after_reactivation(registration_completed=False) is UserStatus.REGISTRATION_PENDING
    )


@pytest.mark.parametrize(
    ("link", "same"),
    [
        (OfficialLinkIds("property-2", "sector-governanca", "jt-camareira"), True),
        (OfficialLinkIds("property-1", "sector-governanca", "jt-camareira"), False),
        (OfficialLinkIds("property-2", "sector-recepcao", "jt-camareira"), False),
        (OfficialLinkIds("property-2", "sector-governanca", "jt-recep"), False),
    ],
    ids=["igual", "outra-propriedade", "outro-setor", "outro-cargo"],
)
def test_AChaveJaUsadaSoValeParaOMesmoVinculo(link: OfficialLinkIds, same: bool) -> None:
    """Cenario 2.4: a mesma chave com outro vinculo e reutilizacao."""

    assert ReactivationRequest("fabio", "chave-1", LINK).same_link(link) is same


@pytest.mark.parametrize(
    ("age", "expired"),
    [
        (timedelta(0), False),
        (timedelta(hours=24) - timedelta(seconds=1), False),
        (timedelta(hours=24), True),
        (timedelta(days=3), True),
    ],
)
def test_PendenteVenceComASenhaTemporariaDe24Horas(age: timedelta, expired: bool) -> None:
    """Cenario 2.4: a pendente vencida nao e retomada (RN-AUTH-39)."""

    assert is_expired(NOW - age, NOW) is expired
    # O SQLite dos testes devolve a data sem fuso, sempre em UTC.
    assert is_expired((NOW - age).replace(tzinfo=None), NOW) is expired
