"""Rotas HTTP do files-api."""

from files_api.api.routes.files import router as files_router
from files_api.api.routes.folders import router as folders_router

__all__ = ["files_router", "folders_router"]
