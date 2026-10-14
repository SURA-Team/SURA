"""Modelos SQLAlchemy do org-api."""

from org_api.infrastructure.database.models.property import PropertyModel
from org_api.infrastructure.database.models.sector import SectorModel

__all__ = ["PropertyModel", "SectorModel"]
