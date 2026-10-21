"""Base declarativa SQLAlchemy do files-api."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base comum para os modelos SQLAlchemy do files-api."""
