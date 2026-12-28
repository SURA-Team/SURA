"""Opcoes de propriedade, setor e cargo no alcance de quem consulta (SPEC-019, T010).

A estrutura ativa vem de Estrutura Organizacional numa unica chamada
(`getActiveStructureTree`); aqui ela e cortada pelo alcance da permissao (`Reach`, SPEC-020)
e, no convite e na transferencia, pela trava de cargo inferior do ADR-030. As regras estao
em `specs/019-opcoes-de-filtro-do-servidor/data-model.md`, secoes 4 e 5. Funcao pura: sem
HTTP, banco ou fila.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from users_api.domain.authorization import PermissionScope
from users_api.domain.scope import Reach

# --- Estrutura ativa (data-model.md, secao 2) ---------------------------------------------


@dataclass(frozen=True, slots=True)
class ActiveProperty:
    id: str
    name: str
    type: str


@dataclass(frozen=True, slots=True)
class ActiveSector:
    id: str
    name: str
    job_title_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ActiveJobTitle:
    id: str
    name: str
    parent_job_title_id: str | None


@dataclass(frozen=True, slots=True)
class ActiveStructure:
    """Estrutura ativa, em ordem alfabetica em cada lista.

    `property_type_sectors` leva o tipo de propriedade aos setores dele (ADR-017).
    """

    properties: tuple[ActiveProperty, ...]
    property_type_sectors: Mapping[str, tuple[str, ...]]
    sectors: tuple[ActiveSector, ...]
    job_titles: tuple[ActiveJobTitle, ...]


# --- Opcoes (`StructureOptions` do contrato de Usuarios) ---------------------------------


@dataclass(frozen=True, slots=True)
class NamedOption:
    id: str
    name: str


@dataclass(frozen=True, slots=True)
class SectorOption:
    id: str
    name: str
    job_titles: tuple[NamedOption, ...]


@dataclass(frozen=True, slots=True)
class PropertyOption:
    id: str
    name: str
    sectors: tuple[SectorOption, ...]


@dataclass(frozen=True, slots=True)
class StructureOptions:
    """Arvore cortada; `fixed_*` sao os campos travados pelo escopo (regra 4)."""

    fixed_property_id: str | None
    fixed_sector_id: str | None
    properties: tuple[PropertyOption, ...]


def descendant_job_title_ids(
    job_titles: tuple[ActiveJobTitle, ...], ancestor_id: str
) -> frozenset[str]:
    """Cargos inferiores a `ancestor_id`: os que o tem na cadeia de superiores (secao 5).

    O proprio cargo nao entra. Um ciclo, que o org-api impede, encerra a subida.
    """

    parents = {item.id: item.parent_job_title_id for item in job_titles}
    found: set[str] = set()
    for job_title_id in parents:
        visited = {job_title_id}
        current = parents.get(job_title_id)
        while current is not None and current not in visited:
            if current == ancestor_id:
                found.add(job_title_id)
                break
            visited.add(current)
            current = parents.get(current)

    return frozenset(found)


def build_structure_options(
    tree: ActiveStructure, reach: Reach, restrict_job_titles: bool
) -> StructureOptions:
    """Corta a estrutura ativa pelo alcance (data-model.md, secao 4, regras 1 a 6).

    `restrict_job_titles` e verdadeiro no convite e na transferencia: com escopo, so os
    cargos inferiores ao de quem consulta (ADR-030). No filtro, todos os cargos do setor.
    """

    link = None if reach.unrestricted else reach.link
    if not reach.unrestricted and link is None:
        # Escopo sem vinculo: a aplicacao recusa com 403 antes; aqui nada fica no alcance.
        return StructureOptions(None, None, ())

    sector_only = reach.sector_only

    # Regra 1: propriedades.
    properties = (
        tree.properties
        if link is None
        else tuple(prop for prop in tree.properties if prop.id == link.property_id)
    )

    # Regra 3: cargos.
    allowed_job_titles: frozenset[str] | None = None
    if link is not None and restrict_job_titles:
        allowed_job_titles = descendant_job_title_ids(tree.job_titles, link.job_title_id)
    job_title_names = {item.id: item.name for item in tree.job_titles}
    sectors_by_id = {sector.id: sector for sector in tree.sectors}

    def sector_option(sector: ActiveSector) -> SectorOption:
        return SectorOption(
            id=sector.id,
            name=sector.name,
            job_titles=tuple(
                NamedOption(id=job_title_id, name=job_title_names[job_title_id])
                for job_title_id in sector.job_title_ids
                if job_title_id in job_title_names
                and (allowed_job_titles is None or job_title_id in allowed_job_titles)
            ),
        )

    # Regra 2: setores de cada propriedade, pelo tipo dela; com so `sector`, so o do vinculo.
    def property_option(prop: ActiveProperty) -> PropertyOption:
        sector_ids = tree.property_type_sectors.get(prop.type, ())
        if link is not None and sector_only:
            sector_ids = tuple(item for item in sector_ids if item == link.sector_id)
        return PropertyOption(
            id=prop.id,
            name=prop.name,
            sectors=tuple(
                sector_option(sectors_by_id[sector_id])
                for sector_id in sector_ids
                if sector_id in sectors_by_id
            ),
        )

    # Regra 4: campos travados.
    fixed_property_id: str | None = None
    fixed_sector_id: str | None = None
    if link is not None:
        if PermissionScope.PROPERTY.value in reach.scopes:
            fixed_property_id = link.property_id
        elif sector_only:
            fixed_property_id = link.property_id
            fixed_sector_id = link.sector_id

    # Regras 5 e 6: ramos vazios ficam; a ordem e a da estrutura ativa.
    return StructureOptions(
        fixed_property_id=fixed_property_id,
        fixed_sector_id=fixed_sector_id,
        properties=tuple(property_option(prop) for prop in properties),
    )
