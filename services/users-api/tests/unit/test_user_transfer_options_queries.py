"""Ordem das recusas e `currentLink` de `getUserTransferOptions` (SPEC-019, T040).

data-model.md, secoes 4 e 6; research D8.
"""

from __future__ import annotations

import pytest
from structure_options_queries_support import GERENTE, RECEP, build_queries

from users_api.application.errors import (
    PermissionDeniedError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.domain.permissions import (
    USERS_READ,
    USERS_TRANSFER,
    GrantedPermission,
    Principal,
)
from users_api.domain.transfer import Requester, TransferSubject
from users_api.domain.user_query import OfficialLinkIds

SCOPED = Principal((GrantedPermission(USERS_TRANSFER, "property"),), user_id="gerente")
UNRESTRICTED = Principal((GrantedPermission(USERS_TRANSFER),), user_id="gerente")
OTHER_PROPERTY = OfficialLinkIds("p-2", "s-rec", "c-rec")


def _subject(user_id: str, status: str = "active", link=RECEP, admin: bool = False):
    return TransferSubject(user_id, status, link, frozenset({"admin"} if admin else {"recepcao"}))


def _queries(*subjects: TransferSubject, requester_admin: bool = False, **kwargs):
    return build_queries(
        subjects={s.user_id: s for s in subjects},
        requesters={"gerente": Requester(GERENTE, requester_admin)},
        **kwargs,
    )


def _call(queries, principal=SCOPED, user_id: str = "alvo"):
    return queries.transfer_options(principal, user_id, "token", "corr-1")


def test_1_SemPermissaoNaoLeNada() -> None:
    queries, calls = _queries(_subject("alvo"))

    with pytest.raises(PermissionDeniedError):
        _call(queries, Principal((GrantedPermission(USERS_READ),), user_id="gerente"))

    assert calls.log == []


def test_2_InexistenteE404SemEscopoE403ComEscopo() -> None:
    queries, _ = _queries()
    with pytest.raises(UserNotFoundError):
        _call(queries, UNRESTRICTED)
    with pytest.raises(PermissionDeniedError):
        _call(queries, SCOPED)


@pytest.mark.parametrize(
    ("status", "error"),
    [
        ("inactive", UserAlreadyInactiveError),
        ("invited", UserInvalidStateError),
        ("invitation_expired", UserInvalidStateError),
        ("invitation_cancelled", UserInvalidStateError),
    ],
)
def test_3_SituacaoAntesDasTravas(status: str, error: type[Exception]) -> None:
    queries, calls = _queries(_subject("alvo", status, link=OTHER_PROPERTY))

    with pytest.raises(error):
        _call(queries)

    assert not any(item.startswith("requester") for item in calls.log)


def test_4_TravaDoAdminAntesDaTravaDoCargo() -> None:
    queries, calls = _queries(_subject("alvo", admin=True))

    with pytest.raises(PermissionDeniedError):
        _call(queries)

    assert not any(item.startswith("ancestors") for item in calls.log)


def test_5_TravaDoCargoAntesDoAlcance() -> None:
    queries, calls = _queries(_subject("alvo", link=OfficialLinkIds("p-1", "s-rec", "c-ger")))

    with pytest.raises(PermissionDeniedError):
        _call(queries)

    assert "structure" not in calls.log


def test_6_OrigemForaDoAlcance() -> None:
    queries, calls = _queries(_subject("alvo", link=OTHER_PROPERTY))

    with pytest.raises(PermissionDeniedError):
        _call(queries)

    assert calls.log[-1] == "ancestors:c-rec"


def test_7_EstruturaIndisponivelDepoisDasRecusas() -> None:
    queries, calls = _queries(_subject("alvo"), structure_error=StructureUnavailableError())

    with pytest.raises(StructureUnavailableError):
        _call(queries)

    assert calls.log[-1] == "structure"


def test_AdminSemEscopoNaoConsultaAArvoreDeCargos() -> None:
    queries, calls = _queries(_subject("alvo", link=OTHER_PROPERTY), requester_admin=True)

    result = _call(queries, UNRESTRICTED)

    assert not any(item.startswith("ancestors") for item in calls.log)
    assert result.options.fixed_property_id is None


def test_CurrentLinkComNomesDaEstruturaAtiva() -> None:
    queries, calls = _queries(_subject("alvo"))

    result = _call(queries)

    assert result.current_link is not None
    assert result.current_link.job_title.name == "Recepcionista"
    assert "names" not in calls.log


def test_CurrentLinkComRegistroInativadoUsaAConsultaDeGetUser() -> None:
    link = OfficialLinkIds("p-1", "s-rec", "c-extinto")
    queries, calls = _queries(_subject("alvo", link=link), requester_admin=True)

    result = _call(queries, UNRESTRICTED)

    assert result.current_link is not None
    assert result.current_link.job_title.name == "nome-c-extinto"
    assert calls.log[-1] == "names"


def test_CurrentLinkNuloSemVinculo() -> None:
    queries, _ = _queries(_subject("alvo", link=None), requester_admin=True)

    assert _call(queries, UNRESTRICTED).current_link is None
