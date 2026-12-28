"""`countStructureUserLinks` do Servico de Usuarios (SPEC-010, D4, D10, D14 e D24).

Usa o `UsersApiLinkCountClient`, com o timeout, a retentativa, o circuit breaker e o token de
servico das demais contagens. Sem cache: a contagem decide uma escrita.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from org_api.application.ports.structure_link_counter import (
    StructureLinkCount,
    StructureLinkCountUnavailableError,
)
from org_api.infrastructure.clients.users_api_collaborator_counter import (
    UsersApiLinkCountClient,
)

STRUCTURE_LINK_COUNTS_PATH = "users/structure-link-counts"
MAX_JOB_TITLE_IDS_PER_CALL = 100


class UsersApiStructureLinkCounter:
    """Implementa o port StructureLinkCounter para uma requisicao."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        return self._count(sector_id, [None])[None]

    def count_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> Mapping[str, StructureLinkCount]:
        unique_ids = list(dict.fromkeys(job_title_ids))
        counts: dict[str, StructureLinkCount] = {}

        for start in range(0, len(unique_ids), MAX_JOB_TITLE_IDS_PER_CALL):
            chunk = unique_ids[start : start + MAX_JOB_TITLE_IDS_PER_CALL]
            found = self._count(sector_id, chunk)
            counts.update({job_title_id: found[job_title_id] for job_title_id in chunk})

        return counts

    def _count(
        self, sector_id: str | None, job_title_ids: Sequence[str | None]
    ) -> dict[str | None, StructureLinkCount]:
        """Uma chamada; `[None]` pede so o setor, cujo item vem sem cargo."""

        params = [("sectorId", sector_id)] if sector_id is not None else []
        params += [("jobTitleId", item) for item in job_title_ids if item is not None]

        return self._client.fetch(
            STRUCTURE_LINK_COUNTS_PATH,
            params,
            lambda body: _parse_counts(body, sector_id, job_title_ids),
            self._access_token,
            self._correlation_id,
            StructureLinkCountUnavailableError,
        )


def _parse_counts(
    body: Any, sector_id: str | None, job_title_ids: Sequence[str | None]
) -> dict[str | None, StructureLinkCount]:
    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    counts: dict[str | None, StructureLinkCount] = {}
    for item in items:
        if item["sectorId"] != sector_id:
            raise ValueError("A resposta trouxe a contagem de outro setor.")
        counts[item["jobTitleId"]] = StructureLinkCount(
            linked_users_count=_non_negative_int(item["linkedUsersCount"]),
            pending_invitations_count=_non_negative_int(item["pendingInvitationsCount"]),
        )

    if any(job_title_id not in counts for job_title_id in job_title_ids):
        raise KeyError("A resposta nao trouxe todas as contagens pedidas.")

    return counts


def _non_negative_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise TypeError("Contagem em formato invalido.")

    return value
