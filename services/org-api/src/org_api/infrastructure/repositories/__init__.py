"""Repositorios do org-api."""

from org_api.infrastructure.repositories.empty_sector_catalog import (
    EmptySectorCatalog,
    InMemorySectorCatalog,
)
from org_api.infrastructure.repositories.in_memory_property_repository import (
    InMemoryPropertyRepository,
)
from org_api.infrastructure.repositories.in_memory_property_type_sector_repository import (
    InMemoryPropertyTypeSectorRepository,
)
from org_api.infrastructure.repositories.postgres_property_repository import (
    PostgresPropertyRepository,
)
from org_api.infrastructure.repositories.postgres_property_type_sector_repository import (
    PostgresPropertyTypeSectorRepository,
)

__all__ = [
    "EmptySectorCatalog",
    "InMemoryPropertyRepository",
    "InMemoryPropertyTypeSectorRepository",
    "InMemorySectorCatalog",
    "PostgresPropertyRepository",
    "PostgresPropertyTypeSectorRepository",
]
