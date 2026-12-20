"""Dubles dos casos de uso das opcoes (SPEC-019, T025, T033 e T040)."""

from __future__ import annotations

from dataclasses import dataclass, field

from users_api.application.ports.official_link import UserOfficialLink
from users_api.application.structure_options_queries import StructureOptionsQueries
from users_api.domain.invitation import LinkNames
from users_api.domain.structure_options import (
    ActiveJobTitle,
    ActiveProperty,
    ActiveSector,
    ActiveStructure,
)
from users_api.domain.transfer import Requester, TransferSubject
from users_api.domain.user_query import OfficialLinkIds

TREE = ActiveStructure(
    properties=(ActiveProperty("p-1", "Hotel Batel", "hotel"),),
    property_type_sectors={"hotel": ("s-rec",)},
    sectors=(ActiveSector("s-rec", "Recepção", ("c-ger", "c-rec")),),
    job_titles=(
        ActiveJobTitle("c-ger", "Gerente", None),
        ActiveJobTitle("c-rec", "Recepcionista", "c-ger"),
    ),
)
PARENTS = {"c-rec": "c-ger"}
GERENTE = OfficialLinkIds("p-1", "s-rec", "c-ger")
RECEP = OfficialLinkIds("p-1", "s-rec", "c-rec")


@dataclass
class Calls:
    log: list[str] = field(default_factory=list)


@dataclass
class Links:
    calls: Calls
    found: dict[str, OfficialLinkIds | None]

    def find(self, user_id: str) -> UserOfficialLink | None:
        self.calls.log.append(f"link:{user_id}")
        if user_id not in self.found:
            return None
        return UserOfficialLink(user_id, self.found[user_id])


@dataclass
class Structure:
    calls: Calls
    error: Exception | None = None

    def active_structure(self, correlation_id: str | None) -> ActiveStructure:
        self.calls.log.append("structure")
        if self.error is not None:
            raise self.error
        return TREE


@dataclass
class Transfers:
    calls: Calls
    subjects: dict[str, TransferSubject]
    requesters: dict[str, Requester]

    def subject(self, user_id: str) -> TransferSubject | None:
        self.calls.log.append(f"subject:{user_id}")
        return self.subjects.get(user_id)

    def requester(self, user_id: str | None) -> Requester:
        self.calls.log.append(f"requester:{user_id}")
        return self.requesters.get(user_id or "", Requester(None, False))


@dataclass
class Hierarchy:
    calls: Calls

    def ancestors(self, job_title_id, access_token, correlation_id):
        self.calls.log.append(f"ancestors:{job_title_id}")
        parent = PARENTS.get(job_title_id)
        return () if parent is None else (parent,)


@dataclass
class Names:
    calls: Calls

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        self.calls.log.append("names")
        return LinkNames(
            properties={p: f"nome-{p}" for p in property_ids},
            sectors={s: f"nome-{s}" for s in sector_ids},
            job_titles={j: f"nome-{j}" for j in job_title_ids},
        )


def build_queries(
    subjects: dict[str, TransferSubject] | None = None,
    requesters: dict[str, Requester] | None = None,
    links: dict[str, OfficialLinkIds | None] | None = None,
    structure_error: Exception | None = None,
) -> tuple[StructureOptionsQueries, Calls]:
    calls = Calls()
    queries = StructureOptionsQueries(
        structure=Structure(calls, structure_error),
        links=Links(calls, links or {"gerente": GERENTE}),
        transfers=Transfers(calls, subjects or {}, requesters or {}),
        hierarchy=Hierarchy(calls),
        names=Names(calls),
    )
    return queries, calls
