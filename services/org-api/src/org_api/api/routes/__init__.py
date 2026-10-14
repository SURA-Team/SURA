"""Rotas HTTP do org-api."""

from org_api.api.routes.properties import router as properties_router
from org_api.api.routes.property_types import router as property_types_router
from org_api.api.routes.sectors import router as sectors_router

__all__ = ["properties_router", "property_types_router", "sectors_router"]
