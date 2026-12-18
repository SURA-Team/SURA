"""Apoio dos testes das seis operacoes de inativacao e de retirada (SPEC-010, historia 1).

Cada `BlockedOperation` prepara o registro, pede a operacao e le o que ela alteraria. Usa a
ligacao real do `org-api`, com o Servico de Usuarios simulado no transporte HTTP.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from structure_integration_support import IntegrationContext

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType

NOW = datetime(2026, 12, 14, tzinfo=UTC)


@dataclass(frozen=True)
class BlockedOperation:
    """Uma das seis operacoes, pronta para ser pedida sem impedimento.

    `block` cria so o impedimento, com quatro usuarios quando ele for de usuarios: tudo o mais
    fica zerado, e `blocked_details` e o `details` esperado. `state` le o registro direto do
    repositorio, sem o Servico de Usuarios.
    """

    method: str
    path: str
    body: dict[str, Any] | None
    etag: str | None
    success_status: int
    block: Callable[[], None]
    blocked_code: str
    blocked_details: dict[str, Any]
    state: Callable[[], Any]


def request(integ: IntegrationContext, operation: BlockedOperation, if_match: str | None):
    headers = dict(integ.headers)
    if if_match is not None:
        headers["If-Match"] = if_match

    return integ.client.request(
        operation.method, f"/api/v1{operation.path}", json=operation.body, headers=headers
    )


def save_property(
    integ: IntegrationContext,
    property_id: str = "property-1",
    name: str = "Hotel Centro",
) -> str:
    """Grava a propriedade direto no repositorio: o cadastro nao e o assunto dos testes."""

    number = len(integ.properties.list_by_type(PropertyType.HOTEL))
    integ.properties.save(
        Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=PropertyData(
                name=name,
                document=f"111111110001{number:02d}",
                type=PropertyType.HOTEL,
                status=PropertyStatus.ACTIVE,
                state_code="PR",
                city="Curitiba",
                zip_code="80000100",
                address_line="Rua A, 1",
            ),
            created_at=NOW,
            updated_at=NOW,
        ),
        NO_HISTORY,
    )

    return property_id


def inactivate_property(integ: IntegrationContext, property_id: str, if_match: str = '"v1"'):
    return integ.client.post(
        f"/api/v1/properties/{property_id}/inactivate",
        headers={**integ.headers, "If-Match": if_match},
    )


def _property_inactivation(integ: IntegrationContext) -> BlockedOperation:
    property_id = save_property(integ)

    return BlockedOperation(
        method="POST",
        path=f"/properties/{property_id}/inactivate",
        body=None,
        etag='"v1"',
        success_status=200,
        block=lambda: integ.users.property_counts.update({property_id: (4, 0)}),
        blocked_code="PROPERTY_HAS_LINKED_USERS",
        blocked_details={"linkedUsersCount": 4, "effects": {"pendingInvitationsCount": 0}},
        state=lambda: integ.properties.get_by_id(property_id),
    )


def _sector_inactivation(integ: IntegrationContext) -> BlockedOperation:
    sector_id = integ.create_sector()["id"]

    def block() -> None:
        assert integ.replace_type_sectors("hotel", [sector_id]).status_code == 200

    return BlockedOperation(
        method="POST",
        path=f"/sectors/{sector_id}/inactivate",
        body=None,
        etag='"v1"',
        success_status=200,
        block=block,
        blocked_code="SECTOR_HAS_LINKED_USERS",
        blocked_details={
            "propertyTypes": ["hotel"],
            "effects": {"pendingInvitationsCount": 0, "removedJobTitlesCount": 0},
        },
        state=lambda: integ.sectors.get_by_id(sector_id),
    )


def _job_title_inactivation(integ: IntegrationContext) -> BlockedOperation:
    job_title_id = integ.create_job_title("Recepcionista")["id"]

    return BlockedOperation(
        method="POST",
        path=f"/job-titles/{job_title_id}/inactivate",
        body=None,
        etag=None,
        success_status=200,
        block=lambda: integ.users.structure_counts.update({(None, job_title_id): (4, 0)}),
        blocked_code="JOB_TITLE_HAS_LINKED_USERS",
        blocked_details={
            "linkedUsersCount": 4,
            "effects": {"pendingInvitationsCount": 0, "subordinatesCount": 0},
        },
        state=lambda: integ.job_titles.get_by_id(job_title_id),
    )


def _job_title_deletion(integ: IntegrationContext) -> BlockedOperation:
    job_title_id = integ.create_job_title("Recepcionista")["id"]

    return BlockedOperation(
        method="DELETE",
        path=f"/job-titles/{job_title_id}",
        body=None,
        etag=None,
        success_status=204,
        block=lambda: integ.users.structure_counts.update({(None, job_title_id): (4, 0)}),
        blocked_code="JOB_TITLE_IN_USE",
        blocked_details={"sectorsCount": 0, "linkedUsersCount": 4},
        state=lambda: integ.job_titles.get_by_id(job_title_id),
    )


def _sector_removal_from_type(integ: IntegrationContext) -> BlockedOperation:
    property_id = save_property(integ)
    sector_id = integ.create_sector()["id"]
    assert integ.replace_type_sectors("hotel", [sector_id]).status_code == 200

    return BlockedOperation(
        method="PUT",
        path="/property-types/hotel/sectors",
        body={"sectorIds": []},
        etag='"v2"',
        success_status=200,
        block=lambda: integ.users.counts.update({(sector_id, property_id): (4, 0)}),
        blocked_code="SECTOR_HAS_LINKED_USERS",
        blocked_details={
            "sectors": [
                {
                    "id": sector_id,
                    "name": "Recepção",
                    "properties": [
                        {
                            "id": property_id,
                            "name": "Hotel Centro",
                            "linkedUsersCount": 4,
                            "effects": {"pendingInvitationsCount": 0},
                        }
                    ],
                }
            ],
            "effects": {"pendingInvitationsCount": 0},
        },
        state=lambda: integ.property_type_sectors.get(PropertyType.HOTEL),
    )


def _job_title_removal_from_sector(integ: IntegrationContext) -> BlockedOperation:
    sector_id = integ.create_sector()["id"]
    job_title_id = integ.create_job_title("Recepcionista")["id"]
    assert integ.replace_sector_job_titles(sector_id, [job_title_id]).status_code == 200

    return BlockedOperation(
        method="PUT",
        path=f"/sectors/{sector_id}/job-titles",
        body={"jobTitleIds": []},
        etag='"v2"',
        success_status=200,
        block=lambda: integ.users.structure_counts.update({(sector_id, job_title_id): (4, 0)}),
        blocked_code="JOB_TITLE_HAS_LINKED_USERS",
        blocked_details={
            "jobTitles": [
                {
                    "id": job_title_id,
                    "name": "Recepcionista",
                    "linkedUsersCount": 4,
                    "effects": {"pendingInvitationsCount": 0},
                }
            ],
            "effects": {"pendingInvitationsCount": 0},
        },
        state=lambda: integ.sector_job_titles.get(sector_id),
    )


OPERATIONS: dict[str, Callable[[IntegrationContext], BlockedOperation]] = {
    "inactivateProperty": _property_inactivation,
    "inactivateSector": _sector_inactivation,
    "inactivateJobTitle": _job_title_inactivation,
    "deleteJobTitle": _job_title_deletion,
    "replacePropertyTypeSectors": _sector_removal_from_type,
    "replaceSectorJobTitles": _job_title_removal_from_sector,
}
# Os cargos nao tem versao: o contrato so exige o `If-Match` nestas quatro (FR-006).
VERSIONED_OPERATIONS = (
    "inactivateProperty",
    "inactivateSector",
    "replacePropertyTypeSectors",
    "replaceSectorJobTitles",
)
