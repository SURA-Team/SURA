"""Erros dos casos de uso do users-api."""

from __future__ import annotations


class UserNotFoundError(Exception):
    """O usuario consultado nao existe."""
