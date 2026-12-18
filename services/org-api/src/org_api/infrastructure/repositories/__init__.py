"""Repositorios do org-api."""

from org_api.infrastructure.repositories.empty_sector_catalog import (
    InMemorySectorCatalog,
)
from org_api.infrastructure.repositories.in_memory_code_sequence import (
    InMemoryCodeSequence,
)
from org_api.infrastructure.repositories.in_memory_history_repository import (
    InMemoryHistoryRepository,
)
from org_api.infrastructure.repositories.in_memory_job_title_repository import (
    InMemoryJobTitleRepository,
)
from org_api.infrastructure.repositories.in_memory_property_manager_change_repository import (
    InMemoryPropertyManagerChangeRepository,
)
from org_api.infrastructure.repositories.in_memory_property_repository import (
    InMemoryPropertyRepository,
)
from org_api.infrastructure.repositories.in_memory_property_sector_manager_repository import (
    InMemoryPropertySectorManagerRepository,
)
from org_api.infrastructure.repositories.in_memory_property_type_sector_repository import (
    InMemoryPropertyTypeSectorRepository,
)
from org_api.infrastructure.repositories.in_memory_sector_job_title_repository import (
    InMemorySectorJobTitleRepository,
)
from org_api.infrastructure.repositories.in_memory_sector_repository import (
    InMemorySectorRepository,
)
from org_api.infrastructure.repositories.postgres_code_sequence import (
    PostgresCodeSequence,
)
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)
from org_api.infrastructure.repositories.postgres_job_title_repository import (
    PostgresJobTitleRepository,
)
from org_api.infrastructure.repositories.postgres_property_manager_change_repository import (
    PostgresPropertyManagerChangeRepository,
)
from org_api.infrastructure.repositories.postgres_property_repository import (
    PostgresPropertyRepository,
)
from org_api.infrastructure.repositories.postgres_property_sector_manager_repository import (
    PostgresPropertySectorManagerRepository,
)
from org_api.infrastructure.repositories.postgres_property_type_sector_repository import (
    PostgresPropertyTypeSectorRepository,
)
from org_api.infrastructure.repositories.postgres_sector_job_title_repository import (
    PostgresSectorJobTitleRepository,
)
from org_api.infrastructure.repositories.postgres_sector_repository import (
    PostgresSectorRepository,
)
from org_api.infrastructure.repositories.property_type_sector_link_inspector import (
    PropertyTypeSectorLinkInspector,
)
from org_api.infrastructure.repositories.repository_sector_catalog import (
    RepositorySectorCatalog,
)
from org_api.infrastructure.repositories.sector_list_job_title_usage_inspector import (
    SectorListJobTitleUsageInspector,
)

__all__ = [
    "InMemoryCodeSequence",
    "InMemoryHistoryRepository",
    "InMemoryJobTitleRepository",
    "InMemoryPropertyManagerChangeRepository",
    "InMemoryPropertyRepository",
    "InMemoryPropertySectorManagerRepository",
    "InMemoryPropertyTypeSectorRepository",
    "InMemorySectorCatalog",
    "InMemorySectorJobTitleRepository",
    "InMemorySectorRepository",
    "PostgresCodeSequence",
    "PostgresHistoryRepository",
    "PostgresJobTitleRepository",
    "PostgresPropertyManagerChangeRepository",
    "PostgresPropertyRepository",
    "PostgresPropertySectorManagerRepository",
    "PostgresPropertyTypeSectorRepository",
    "PostgresSectorJobTitleRepository",
    "PostgresSectorRepository",
    "PropertyTypeSectorLinkInspector",
    "RepositorySectorCatalog",
    "SectorListJobTitleUsageInspector",
]
