"""Filtro de situacao de `listUsers` convertido em conjunto de situacoes (SPEC-015, D2)."""

from __future__ import annotations

import pytest

from users_api.domain.user import UserStatus
from users_api.domain.user_query import UserSearch, UserStatusFilter, statuses_of


def test_OFiltroTemAsSituacoesEOAgregado() -> None:
    assert {item.value for item in UserStatusFilter} == {
        *(status.value for status in UserStatus),
        "pendingInvitation",
    }


def test_ConvitePendenteJuntaConvidadoEConviteExpirado() -> None:
    assert statuses_of(UserStatusFilter.PENDING_INVITATION) == {
        UserStatus.INVITED,
        UserStatus.INVITATION_EXPIRED,
    }


@pytest.mark.parametrize("status", list(UserStatus))
def test_CadaSituacaoViraOConjuntoSoDela(status: UserStatus) -> None:
    assert statuses_of(UserStatusFilter(status.value)) == {status}


def test_SemFiltroOConjuntoFicaNulo() -> None:
    # Nulo continua sendo "todas menos `inactive`" (RN-ORG-167), aplicado na consulta.
    assert statuses_of(None) is None
    assert UserSearch().statuses is None


def test_ABuscaPorEmailNasceDesligada() -> None:
    # ADR-055, item 5: um uso novo da busca erra para o lado que nao revela o e-mail.
    assert UserSearch(text="pereira@").search_email is False
