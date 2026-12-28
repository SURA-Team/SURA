"""Rotas HTTP do auth-api."""

from auth_api.api.routes.auth import router as auth_router
from auth_api.api.routes.keys import router as keys_router

__all__ = ["auth_router", "keys_router"]

