"""Clientes de dependencias externas do org-api."""

from org_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from org_api.infrastructure.clients.brasilapi_company_provider import (
    BrasilApiCompanyProvider,
)
from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from org_api.infrastructure.clients.files_api_photo_file_links import (
    FilesApiPhotoFileLinks,
    FilesApiPhotoFileLinksClient,
)
from org_api.infrastructure.clients.files_api_photo_url_resolver import (
    FilesApiPhotoUrlResolver,
    FilesApiReadUrlClient,
)
from org_api.infrastructure.clients.users_api_collaborator_counter import (
    UsersApiCollaboratorCounter,
    UsersApiLinkCountClient,
    UsersApiPropertyJobTitlesReader,
    UsersApiPropertyUserLinks,
    UsersApiSectorLinkCounter,
)
from org_api.infrastructure.clients.users_api_invitation_canceller import (
    UsersApiInvitationCancellationClient,
    UsersApiInvitationCanceller,
)
from org_api.infrastructure.clients.users_api_official_link_client import (
    UsersApiOfficialLinkClient,
    UsersApiOfficialLinkReader,
)
from org_api.infrastructure.clients.users_api_property_manager_directory import (
    UsersApiPropertyManagerClient,
    UsersApiPropertyManagerDirectory,
)
from org_api.infrastructure.clients.users_api_property_type_sector_inspector import (
    UsersApiPropertyTypeSectorInspector,
)
from org_api.infrastructure.clients.users_api_sector_collaborator_counter import (
    UsersApiSectorCollaboratorCounter,
)
from org_api.infrastructure.clients.users_api_structure_link_counter import (
    UsersApiStructureLinkCounter,
)
from org_api.infrastructure.clients.users_api_user_lookup import (
    UsersApiUserLookup,
    UsersApiUserLookupClient,
)
from org_api.infrastructure.clients.viacep_address_provider import ViaCepAddressProvider

__all__ = [
    "AuthApiPermissionResolver",
    "BrasilApiCompanyProvider",
    "CircuitBreaker",
    "CircuitOpenError",
    "FilesApiPhotoFileLinks",
    "FilesApiPhotoFileLinksClient",
    "FilesApiPhotoUrlResolver",
    "FilesApiReadUrlClient",
    "UsersApiCollaboratorCounter",
    "UsersApiInvitationCancellationClient",
    "UsersApiInvitationCanceller",
    "UsersApiLinkCountClient",
    "UsersApiOfficialLinkClient",
    "UsersApiOfficialLinkReader",
    "UsersApiPropertyJobTitlesReader",
    "UsersApiPropertyManagerClient",
    "UsersApiPropertyManagerDirectory",
    "UsersApiPropertyTypeSectorInspector",
    "UsersApiPropertyUserLinks",
    "UsersApiSectorCollaboratorCounter",
    "UsersApiSectorLinkCounter",
    "UsersApiStructureLinkCounter",
    "UsersApiUserLookup",
    "UsersApiUserLookupClient",
    "ViaCepAddressProvider",
]
