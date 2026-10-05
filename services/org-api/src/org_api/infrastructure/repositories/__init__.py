"""Repositorios do org-api."""

from org_api.infrastructure.repositories.empty_job_title_catalog import (
    EmptyJobTitleCatalog,
)
from org_api.infrastructure.repositories.in_memory_audit_repository import (
    InMemoryAuditRepository,
)
from org_api.infrastructure.repositories.in_memory_property_repository import (
    InMemoryPropertyRepository,
)
from org_api.infrastructure.repositories.in_memory_sector_repository import (
    InMemorySectorRepository,
)
from org_api.infrastructure.repositories.postgres_audit_repository import (
    PostgresAuditRepository,
)
from org_api.infrastructure.repositories.postgres_property_repository import (
    PostgresPropertyRepository,
)
from org_api.infrastructure.repositories.postgres_sector_repository import (
    PostgresSectorRepository,
)

__all__ = [
    "EmptyJobTitleCatalog",
    "InMemoryAuditRepository",
    "InMemoryPropertyRepository",
    "InMemorySectorRepository",
    "PostgresAuditRepository",
    "PostgresPropertyRepository",
    "PostgresSectorRepository",
]
