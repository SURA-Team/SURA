"""Rotas HTTP do org-api."""

from org_api.api.routes.job_titles import router as job_titles_router
from org_api.api.routes.properties import router as properties_router

__all__ = ["job_titles_router", "properties_router"]
