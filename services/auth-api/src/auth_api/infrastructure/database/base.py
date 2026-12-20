"""Base declarativa SQLAlchemy do auth-api.

As tabelas de dominio serao adicionadas nas proximas partes.
"""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base comum para modelos SQLAlchemy do auth-api."""
