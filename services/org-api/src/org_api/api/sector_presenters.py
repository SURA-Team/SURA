"""Conversao dos setores para o formato `Sector` do contrato."""

from __future__ import annotations

from typing import Any

from org_api.api.job_title_presenters import present_job_title
from org_api.application.sector_service import SectorListResult, SectorView
from org_api.domain.sector import SectorType

# Rotulos dos tipos de setor no formulario, como no exemplo de `getSectorFormOptions`.
SECTOR_TYPE_LABELS = {
    SectorType.OPERATIONAL: "Operacional",
    SectorType.ADMINISTRATIVE: "Administrativo",
    SectorType.SUPPORT: "Suporte",
}


def present_sector(view: SectorView) -> dict[str, Any]:
    """Monta o objeto `Sector`.

    `collaboratorsCount` fica de fora enquanto a contagem por setor nao vem do Servico
    de Usuarios. `jobTitles` so aparece quando o caso de uso o preencheu: no cadastro,
    com identificador e nome, e no detalhe, com o `JobTitle` completo (TASK-ORG-010).
    """

    sector = view.sector
    body: dict[str, Any] = {
        "id": sector.sector_id,
        "name": sector.name,
        "type": sector.type.value,
        "presence": [item.value for item in sector.presence],
        "propertiesCount": view.properties_count,
        "status": sector.status.value,
    }

    if view.collaborators_count is not None:
        body["collaboratorsCount"] = view.collaborators_count

    if view.job_titles is not None:
        body["jobTitles"] = [
            {"id": job_title.job_title_id, "name": job_title.name}
            for job_title in view.job_titles
        ]

    if view.listed_job_titles is not None:
        body["jobTitles"] = [present_job_title(job_title) for job_title in view.listed_job_titles]

    return body


def present_sector_list(result: SectorListResult) -> dict[str, Any]:
    """Monta `data` da listagem, com `items` e `pagination`."""

    return {
        "items": [present_sector(view) for view in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }


def present_sector_form_options(types: tuple[SectorType, ...]) -> dict[str, Any]:
    """Monta `data` de `getSectorFormOptions`: so os tipos, sem cargos (ADR-020)."""

    return {
        "types": [
            {"label": SECTOR_TYPE_LABELS[sector_type], "value": sector_type.value}
            for sector_type in types
        ]
    }
