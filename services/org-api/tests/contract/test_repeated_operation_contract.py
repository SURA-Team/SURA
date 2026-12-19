"""A mesma operacao repetida depois de concluida nao cancela de novo (SPEC-010, T040).

Pelo contrato, a inativacao repetida e recusada com o 409 de registro ja inativo, sem chamar o
Servico de Usuarios; a substituicao pela mesma lista conclui com zero. O registro reativado e
inativado de novo e outra operacao, com outra chave, e ja nao encontra os convites.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from inactivation_blocks_support import OPERATIONS, request
from structure_integration_support import IntegrationContext, integration_context


@pytest.fixture
def integ() -> Iterator[IntegrationContext]:
    yield from integration_context()


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("inactivateProperty", "PROPERTY_ALREADY_INACTIVE"),
        ("inactivateSector", "SECTOR_ALREADY_INACTIVE"),
        ("inactivateJobTitle", "JOB_TITLE_ALREADY_INACTIVE"),
    ],
)
def test_InativacaoRepetidaNaoChamaOCancelamentoDeNovo(
    integ: IntegrationContext, name: str, code: str
) -> None:
    operation = OPERATIONS[name](integ)
    integ.users.pending_invitations = 2
    first = request(integ, operation, operation.etag)
    assert first.json()["effects"] == {"cancelledInvitationsCount": 2}

    repeated = request(integ, operation, first.headers.get("ETag"))

    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == code
    assert len(integ.users.cancellations) == 1


@pytest.mark.parametrize("name", ["replacePropertyTypeSectors", "replaceSectorJobTitles"])
def test_SubstituicaoRepetidaConcluiComZero(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)
    integ.users.pending_invitations = 2
    first = request(integ, operation, operation.etag)
    assert first.json()["effects"] == {"cancelledInvitationsCount": 2}

    repeated = request(integ, operation, first.headers["ETag"])

    assert repeated.status_code == 200
    assert repeated.json()["effects"] == {"cancelledInvitationsCount": 0}
    assert len(integ.users.cancellations) == 1


def test_InativarDeNovoDepoisDeReativarUsaOutraChaveEDevolveZero(
    integ: IntegrationContext,
) -> None:
    operation = OPERATIONS["inactivateJobTitle"](integ)
    integ.users.pending_invitations = 2
    assert request(integ, operation, None).json()["effects"]["cancelledInvitationsCount"] == 2
    activate = operation.path.replace("/inactivate", "/activate")
    assert (
        integ.client.post(f"/api/v1{activate}", headers=integ.headers).status_code == 200
    )

    again = request(integ, operation, None)

    assert again.json()["effects"] == {"cancelledInvitationsCount": 0}
    first, second = (body["operationKey"] for body in integ.users.cancellations)
    assert first != second
