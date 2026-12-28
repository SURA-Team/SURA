"""Rotas HTTP do org-api."""

from org_api.api.routes.job_titles import router as job_titles_router
from org_api.api.routes.managed_units import router as managed_units_router
from org_api.api.routes.organizational_managers import (
    router as organizational_managers_router,
)
from org_api.api.routes.properties import router as properties_router
from org_api.api.routes.property_directory import router as property_directory_router
from org_api.api.routes.property_manager_changes import (
    router as property_manager_changes_router,
)
from org_api.api.routes.property_types import router as property_types_router
from org_api.api.routes.sectors import router as sectors_router
from org_api.api.routes.structure_tree import router as structure_tree_router
from org_api.api.routes.unit_managers import router as unit_managers_router

__all__ = [
    "job_titles_router",
    "managed_units_router",
    "organizational_managers_router",
    "properties_router",
    "property_directory_router",
    "property_manager_changes_router",
    "property_types_router",
    "sectors_router",
    "structure_tree_router",
    "unit_managers_router",
]
