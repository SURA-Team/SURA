"""Nomes das unidades donas, a cada resposta, sem replica (SPEC-002; D1 do plano).

O nome da propriedade vem de `lookupPropertiesByIds` e o do setor de
`listPropertyDirectory`, os dois de Estrutura Organizacional. O nome que nao pode ser
obtido vem ausente, e a consulta nao falha (contrato de Arquivos, `FolderOwnerUnit`).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from files_api.application.ports.organization_directory import OrganizationDirectory
from files_api.application.ports.user_access_directory import DirectoryUnavailableError
from files_api.domain.folder import OwnerUnit


@dataclass(frozen=True, slots=True)
class OwnerUnitView:
    property_id: str
    property_name: str | None = None
    sector_id: str | None = None
    sector_name: str | None = None


@dataclass(frozen=True, slots=True)
class UnitNames:
    properties: dict[str, str]
    sectors: dict[tuple[str, str], str]

    def view(self, owner: OwnerUnit) -> OwnerUnitView:
        sector_name = None
        if owner.sector_id is not None:
            sector_name = self.sectors.get((owner.property_id, owner.sector_id))
        return OwnerUnitView(
            property_id=owner.property_id,
            property_name=self.properties.get(owner.property_id),
            sector_id=owner.sector_id,
            sector_name=sector_name,
        )

    def property_name(self, property_id: str | None) -> str | None:
        return self.properties.get(property_id) if property_id else None

    def sector_name(self, property_id: str | None, sector_id: str | None) -> str | None:
        if property_id is None or sector_id is None:
            return None
        return self.sectors.get((property_id, sector_id))


def resolve_unit_names(
    organization: OrganizationDirectory,
    property_ids: Iterable[str],
    sector_pairs: Iterable[tuple[str, str]],
    correlation_id: str | None,
) -> UnitNames:
    properties: dict[str, str] = {}
    sectors: dict[tuple[str, str], str] = {}
    ids = sorted(set(property_ids))
    pairs = set(sector_pairs)
    if ids:
        try:
            found = organization.lookup_properties(ids, correlation_id)
            properties = {pid: info.name for pid, info in found.items()}
        except DirectoryUnavailableError:
            pass
    if pairs:
        try:
            for entry in organization.list_property_directory(correlation_id):
                for sector in entry.sectors:
                    key = (entry.property_id, sector.sector_id)
                    if key in pairs:
                        sectors[key] = sector.name
        except DirectoryUnavailableError:
            pass
    return UnitNames(properties=properties, sectors=sectors)


def names_for_owners(
    organization: OrganizationDirectory,
    owners: Iterable[OwnerUnit],
    correlation_id: str | None,
) -> UnitNames:
    owners = list(owners)
    return resolve_unit_names(
        organization,
        (owner.property_id for owner in owners),
        (
            (owner.property_id, owner.sector_id)
            for owner in owners
            if owner.sector_id is not None
        ),
        correlation_id,
    )
