"""Traducao em SQL da regra do `AccessEvaluator` (SPEC-002, pesquisa R4; ADR-054).

Usada para listar pastas e buscar arquivos, onde avaliar item a item em Python nao
pagina. A paridade com o avaliador e conferida com os casos de
`tests/support/access_cases.py` (T029).

A fonte que nao respondeu chega ao contexto como conjunto vazio ou `None`: o caminho que
dependia dela so nao vale, e o resto da lista aparece (ADR-054, Consequencias).

As subconsultas sao conjuntos nao correlacionados (`IN`), e nao `EXISTS` por linha: o
PostgreSQL resolve cada uma uma vez por consulta, com hash. Com `EXISTS` dentro do `OR`,
ele reavaliava a regra em cada arquivo, e a busca passava da meta do plano (T121).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import CTE, Select, and_, false, or_, select, true
from sqlalchemy.orm import aliased

from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.access import GrantType
from files_api.domain.file import FileAccessMode
from files_api.infrastructure.database.models import (
    AccessGrantModel,
    EmergencyAccessModel,
    FileModel,
    FolderModel,
)


def _grant_applies(grant: Any, scope: VisibilityScope) -> Any:
    """Concessao vigente que alcanca a pessoa (`AccessGrant.applies_to` e `is_active`)."""

    context = scope.context
    targets = []
    if context.roles:
        targets.append(
            and_(
                grant.grant_type == GrantType.ROLE.value,
                grant.role_code.in_(sorted(context.roles)),
            )
        )
    if context.official_property_id is not None:
        targets.append(
            and_(
                grant.grant_type == GrantType.PROPERTY.value,
                grant.property_id == context.official_property_id,
            )
        )
        if context.official_sector_id is not None:
            targets.append(
                and_(
                    grant.grant_type == GrantType.PROPERTY_SECTOR.value,
                    grant.property_id == context.official_property_id,
                    grant.sector_id == context.official_sector_id,
                )
            )
    if context.user_id is not None:
        targets.append(
            and_(
                grant.grant_type == GrantType.USER.value,
                grant.user_id == context.user_id,
                grant.expires_at > scope.now,
            )
        )
    if not targets:
        return false()

    return and_(grant.revoked_at.is_(None), or_(*targets))


def manages_folder(folder: Any, scope: VisibilityScope) -> Any:
    """Responsavel da unidade dona (`AccessContext.manages`, FR-005)."""

    context = scope.context
    clauses = []
    if context.managed_properties:
        clauses.append(
            and_(
                folder.owner_sector_id.is_(None),
                folder.owner_property_id.in_(sorted(context.managed_properties)),
            )
        )
    for property_id, sector_id in sorted(context.managed_property_sectors):
        clauses.append(
            and_(folder.owner_property_id == property_id, folder.owner_sector_id == sector_id)
        )
    return or_(*clauses) if clauses else false()


def with_subfolders(roots: Select[tuple[str]]) -> CTE:
    """As pastas de `roots` e as subpastas ativas delas, em qualquer nivel (coluna `id`)."""

    tree = roots.cte(recursive=True)
    child = aliased(FolderModel)
    return tree.union(
        select(child.id).where(child.parent_id == tree.c.id, child.deleted_at.is_(None))
    )


def _emergency_open(folder: Any, scope: VisibilityScope) -> Any:
    """Emergencia vigente aberta pela propria pessoa `admin` na pasta ou numa pasta acima
    dela (ADR-054, item 5, revisao de 2026-12-13)."""

    context = scope.context
    if context.user_id is None or not context.is_admin:
        return false()
    emergency = aliased(EmergencyAccessModel)
    reached = with_subfolders(
        select(emergency.folder_id.label("id")).where(
            emergency.opened_by_id == context.user_id,
            emergency.expires_at > scope.now,
        )
    )
    return folder.id.in_(select(reached.c.id))


def _implicit_access(folder: Any, scope: VisibilityScope) -> Any:
    """Caminhos que valem nos dois modos do arquivo: Diretoria, responsavel e emergencia."""

    if scope.context.has_read_all:
        return true()
    return or_(manages_folder(folder, scope), _emergency_open(folder, scope))


def _folder_grant_applies(folder: Any, scope: VisibilityScope) -> Any:
    grant = aliased(AccessGrantModel)
    return folder.id.in_(
        select(grant.folder_id).where(
            grant.folder_id.is_not(None), _grant_applies(grant, scope)
        )
    )


def folder_visible(folder: Any, scope: VisibilityScope) -> Any:
    """A pessoa acessa a pasta (`AccessEvaluator.folder`)."""

    return or_(_implicit_access(folder, scope), _folder_grant_applies(folder, scope))


def file_in_folder_visible(scope: VisibilityScope) -> Any:
    """A pessoa acessa o arquivo de pasta (`AccessEvaluator.file`), na pasta ativa."""

    folder = aliased(FolderModel)
    own_folder = aliased(FolderModel)
    grant = aliased(AccessGrantModel)
    by_folder = FileModel.folder_id.in_(
        select(folder.id).where(folder.deleted_at.is_(None), folder_visible(folder, scope))
    )
    by_own_grants = and_(
        FileModel.folder_id.in_(select(own_folder.id).where(own_folder.deleted_at.is_(None))),
        or_(
            FileModel.folder_id.in_(
                select(own_folder.id).where(_implicit_access(own_folder, scope))
            ),
            FileModel.id.in_(
                select(grant.file_id).where(
                    grant.file_id.is_not(None), _grant_applies(grant, scope)
                )
            ),
        ),
    )
    return or_(
        and_(FileModel.access_mode == FileAccessMode.FOLDER.value, by_folder),
        and_(FileModel.access_mode == FileAccessMode.OWN.value, by_own_grants),
    )


def file_visible(scope: VisibilityScope | None) -> Any:
    """Fora de pastas segue a regra da SPEC-001; na pasta, a regra acima."""

    if scope is None:
        return FileModel.folder_id.is_(None)
    return or_(FileModel.folder_id.is_(None), file_in_folder_visible(scope))
