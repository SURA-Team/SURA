"""Base declarativa SQLAlchemy do org-api."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base comum para os modelos SQLAlchemy do org-api."""
