"""Leitura do historico pelo HTTP (SPEC-012, historias 2 e 3).

Duas propriedades do mesmo tipo, um setor nelas e um cargo. O token e o perfil de
`users_api_official_link_stub`, aplicado a `structures.history.read`: SE (sem escopo), PR
(so com escopo, vinculo em `own`), SV (so com escopo, sem vinculo) e AM (os dois). `NO` nao
tem a permissao. O historico comeca vazio, e cada teste grava os itens de que precisa.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from property_contract_support import ContractContext
from property_sector_contract_support import (
    SectorSetup,
    add_job_title,
    scoped_sectors,
)
from users_api_official_link_stub import OfficialLinkStub, scope_principal

from org_api.api.dependencies import get_history_reader, get_permission_resolver
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.history import (
    FieldChange,
    HistoryAction,
    HistoryActor,
    HistoryEntry,
    HistoryOrigin,
    HistoryReference,
    PrimaryManagers,
)
from org_api.domain.permissions import (
    HISTORY_READ,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.scope import HistoryTarget
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.repositories import InMemoryHistoryRepository
from org_api.main import app

NOW = datetime(2026, 12, 14, 13, 0, tzinfo=UTC)
JOB_TITLE_ID = "jt-recepcionista"
UNLINKED_SECTOR_ID = "sector-almoxarifado"
MISSING = "nao-existe"
LISTINGS = (
    "listPropertyHistory",
    "listPropertySectorHistory",
    "listSectorHistory",
    "listJobTitleHistory",
)
EXPORT = "exportPropertySectorHistory"
OPERATIONS = (*LISTINGS, EXPORT)


class _Resolver:
    """Le e edita propriedades sem escopo; o perfil vale so para o historico."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        others = (GrantedPermission(PROPERTIES_READ), GrantedPermission(PROPERTIES_UPDATE))
        if access_token == "NO":
            return Principal("user-sem-permissao", others)

        return scope_principal(access_token, HISTORY_READ, extra=others)


@dataclass
class HistoryReading:
    ctx: ContractContext
    own: SectorSetup
    other: SectorSetup
    links: OfficialLinkStub
    # Setor do cadastro fora do tipo das propriedades.
    unlinked_sector_id: str
    history: InMemoryHistoryRepository = field(default_factory=InMemoryHistoryRepository)

    def url(
        self,
        operation: str,
        property_id: str | None = None,
        sector_id: str | None = None,
        job_title_id: str = JOB_TITLE_ID,
    ) -> str:
        prop = property_id or self.own.property_id
        sector = sector_id or self.own.sector_id
        return {
            "listPropertyHistory": f"/api/v1/properties/{prop}/history",
            "listPropertySectorHistory": f"/api/v1/properties/{prop}/sectors/{sector}/history",
            "listSectorHistory": f"/api/v1/sectors/{sector}/history",
            "listJobTitleHistory": f"/api/v1/job-titles/{job_title_id}/history",
            EXPORT: f"/api/v1/properties/{prop}/sectors/{sector}/history/export",
        }[operation]

    def get(
        self, url: str, params: Sequence[tuple[str, str]] = (), profile: str = "SE"
    ) -> httpx.Response:
        return self.ctx.raw_client.get(
            url, params=list(params), headers={"Authorization": f"Bearer {profile}"}
        )

    def entry(self, operation: str, entry_id: str, **values: Any) -> HistoryEntry:
        """Item que a consulta `operation` traz; sem `occurred_at`, no mesmo instante."""

        keys: dict[str, Any] = {
            "listPropertyHistory": {
                "target": HistoryTarget.PROPERTY,
                "property_id": self.own.property_id,
            },
            "listSectorHistory": {
                "target": HistoryTarget.SECTOR,
                "sector_id": self.own.sector_id,
            },
            "listJobTitleHistory": {
                "target": HistoryTarget.JOB_TITLE,
                "job_title_id": JOB_TITLE_ID,
            },
        }.get(
            operation,
            {
                "target": HistoryTarget.PROPERTY_SECTOR,
                "property_id": self.own.property_id,
                "sector_id": self.own.sector_id,
            },
        )
        defaults = {
            "action": HistoryAction.UPDATED,
            "occurred_at": NOW,
            "actor": HistoryActor("user-010", "Marina Souza"),
        }

        return HistoryEntry(entry_id=entry_id, **{**keys, **defaults, **values})

    def record(self, *entries: HistoryEntry) -> None:
        self.history.append(None, entries)

    def record_many(self, operation: str, count: int, **values: Any) -> None:
        """`item-1` e o mais antigo; um item por minuto."""

        self.record(
            *(
                self.entry(
                    operation,
                    f"item-{number}",
                    occurred_at=NOW + timedelta(minutes=number),
                    **values,
                )
                for number in range(1, count + 1)
            )
        )


def managers_change() -> FieldChange:
    return FieldChange(
        "managers",
        ["user-021"],
        ["user-010", "user-021"],
        (HistoryReference("user-021", "Paulo Lima"),),
        (HistoryReference("user-010", None), HistoryReference("user-021", "Paulo Lima")),
        PrimaryManagers("user-021", "user-010"),
    )


def automatic_change(reading: HistoryReading, operation: str, entry_id: str) -> HistoryEntry:
    """Efeito automatico, com origem, referencias e autor sem nome."""

    return reading.entry(
        operation,
        entry_id,
        action=HistoryAction.MANAGERS_CHANGED,
        changes=(managers_change(),),
        origin=HistoryOrigin.USER_TRANSFERRED,
        actor=HistoryActor("user-099", None),
    )


def history_reading() -> Iterator[HistoryReading]:
    context = scoped_sectors(HISTORY_READ)
    scoped = next(context)
    add_job_title(scoped.ctx, scoped.own.sector_id, JOB_TITLE_ID, "Recepcionista")
    scoped.ctx.sector_repository.save(
        Sector.new(
            UNLINKED_SECTOR_ID, "Almoxarifado", SectorType.OPERATIONAL, NOW, "SET-9001"
        ),
        NO_HISTORY,
    )
    reading = HistoryReading(
        scoped.ctx, scoped.own, scoped.other, scoped.links, UNLINKED_SECTOR_ID
    )
    app.dependency_overrides[get_history_reader] = lambda: reading.history
    app.dependency_overrides[get_permission_resolver] = _Resolver
    try:
        yield reading
    finally:
        context.close()


def item_ids(response: httpx.Response) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]["items"]]
