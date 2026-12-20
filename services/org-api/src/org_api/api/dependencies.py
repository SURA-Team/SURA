"""Dependencias FastAPI do org-api: configuracao, adaptadores, servico e usuario."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session, sessionmaker
from sura_common.service_auth import ServiceTokenProvider
from sura_common.tracing import (
    CORRELATION_ID_HEADER,
    generate_correlation_id,
    get_or_create_correlation_id,
)

from org_api.application.active_structure_tree_queries import ActiveStructureTreeQueries
from org_api.application.address_lookup_service import AddressLookupService
from org_api.application.company_lookup_service import CompanyLookupService
from org_api.application.files_structure_queries import FilesStructureQueries
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.history_service import HistoryService
from org_api.application.invitation_cancellation import InvitationCancellations
from org_api.application.job_title_service import JobTitleService
from org_api.application.official_link_names import OfficialLinkNameResolver
from org_api.application.organizational_manager_queries import (
    OrganizationalManagerQueries,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.collaborator_aggregates import (
    CollaboratorAggregates,
)
from org_api.application.ports.collaborator_counter import CollaboratorCounter
from org_api.application.ports.history_repository import HistoryReader
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.official_link import OfficialLinkReader
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from org_api.application.ports.photo_file_links import PhotoFileLinks
from org_api.application.ports.photo_url_resolver import PhotoUrlResolver
from org_api.application.ports.properties_of_type import PropertiesOfType
from org_api.application.ports.property_counter import PropertyCounter
from org_api.application.ports.property_job_titles import PropertyJobTitlesReader
from org_api.application.ports.property_manager_change_repository import (
    PropertyManagerChangeRepository,
)
from org_api.application.ports.property_manager_directory import (
    PropertyManagerDirectory,
)
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_sector_manager_repository import (
    PropertySectorManagerRepository,
)
from org_api.application.ports.property_type_sector_inspector import (
    PropertyTypeSectorInspector,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.property_user_links import PropertyUserLinks
from org_api.application.ports.sector_catalog import SectorCatalog
from org_api.application.ports.sector_collaborator_counter import (
    SectorCollaboratorCounter,
)
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.sector_link_counter import SectorLinkCounter
from org_api.application.ports.sector_link_inspector import SectorLinkInspector
from org_api.application.ports.sector_repository import SectorRepository
from org_api.application.ports.structure_link_counter import StructureLinkCounter
from org_api.application.ports.user_lookup import UserLookup
from org_api.application.property_form_service import PropertyFormService
from org_api.application.property_sector_service import PropertySectorService
from org_api.application.property_service import PropertyService
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.application.sector_property_management_service import (
    SectorPropertyManagementService,
)
from org_api.application.sector_service import SectorService
from org_api.application.structure_lookup_queries import StructureLookupQueries
from org_api.application.user_manager_change_service import UserManagerChangeService
from org_api.domain.permissions import Principal
from org_api.infrastructure.audit import StructuredLogAuditTrail
from org_api.infrastructure.clients import (
    AuthApiPermissionResolver,
    BrasilApiCompanyProvider,
    CircuitBreaker,
    FilesApiPhotoFileLinksClient,
    FilesApiReadUrlClient,
    UsersApiInvitationCancellationClient,
    UsersApiLinkCountClient,
    UsersApiOfficialLinkClient,
    UsersApiPropertyManagerClient,
    UsersApiPropertyTypeSectorInspector,
    UsersApiSectorCollaboratorCounter,
    UsersApiStructureLinkCounter,
    UsersApiUserLookupClient,
    ViaCepAddressProvider,
)
from org_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from org_api.infrastructure.clients.invitation_cancellation_log import (
    StructuredCancellationFailureLog,
)
from org_api.infrastructure.clients.service_token import (
    FILES_AUDIENCE,
    USERS_AUDIENCE,
    build_service_token_provider,
    service_token_for,
)
from org_api.infrastructure.database import (
    JOB_TITLE_CODE_SEQUENCE_NAME,
    PROPERTY_CODE_SEQUENCE_NAME,
    SECTOR_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryHistoryRepository,
    InMemoryJobTitleRepository,
    InMemoryPropertyManagerChangeRepository,
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
    PostgresCodeSequence,
    PostgresHistoryRepository,
    PostgresJobTitleRepository,
    PostgresPropertyManagerChangeRepository,
    PostgresPropertyRepository,
    PostgresPropertySectorManagerRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
    PropertyTypeSectorLinkInspector,
    RepositorySectorCatalog,
    SectorListJobTitleUsageInspector,
)
from org_api.settings import OrgSettings, load_org_settings


@lru_cache
def get_org_settings() -> OrgSettings:
    return load_org_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return create_session_factory(create_database_engine(get_org_settings().database_url))


@lru_cache
def get_in_memory_history_repository() -> InMemoryHistoryRepository:
    """Historico unico do processo, dividido pelos repositorios em memoria (SPEC-012). No
    PostgreSQL, cada repositorio grava os itens na propria transacao."""

    return InMemoryHistoryRepository()


@lru_cache
def get_history_reader() -> HistoryReader:
    """Leitura do historico gravado pelos repositorios (SPEC-012, D8 e D9)."""

    if get_org_settings().repository_backend == "postgres":
        return PostgresHistoryRepository(get_session_factory())

    return get_in_memory_history_repository()


@lru_cache
def get_property_repository() -> PropertyRepository:
    return build_property_repository(get_org_settings())


@lru_cache
def get_property_code_sequence() -> CodeSequence:
    return build_property_code_sequence(get_org_settings())


@lru_cache
def get_sector_code_sequence() -> CodeSequence:
    return build_sector_code_sequence(get_org_settings())


@lru_cache
def get_job_title_repository() -> JobTitleRepository:
    return build_job_title_repository(get_org_settings())


@lru_cache
def get_job_title_code_sequence() -> CodeSequence:
    return build_job_title_code_sequence(get_org_settings())


@lru_cache
def get_property_type_sector_repository() -> PropertyTypeSectorRepository:
    # Em cache como os demais repositorios: em memoria, os vinculos precisam ser os
    # mesmos para o vinculo por tipo e para a presenca do setor (TASK-ORG-015).
    return build_property_type_sector_repository(get_org_settings(), get_sector_repository())


@lru_cache
def get_audit_trail() -> AuditTrail:
    return StructuredLogAuditTrail(env=get_org_settings().sura_env)


def build_property_repository(settings: OrgSettings) -> PropertyRepository:
    """Escolhe o repositorio de propriedades pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresPropertyRepository(get_session_factory())

    # A inativacao encerra os responsaveis dos setores no mesmo armazenamento (SPEC-009, D7).
    sector_managers = get_property_sector_manager_repository()

    return InMemoryPropertyRepository(
        sector_managers=sector_managers
        if isinstance(sector_managers, InMemoryPropertySectorManagerRepository)
        else None,
        history=get_in_memory_history_repository(),
    )


@lru_cache
def get_property_manager_change_repository() -> PropertyManagerChangeRepository:
    return build_property_manager_change_repository(get_org_settings())


def build_property_manager_change_repository(
    settings: OrgSettings,
) -> PropertyManagerChangeRepository:
    """Operacoes internas aplicadas sobre os responsaveis (SPEC-013, research D5).

    Em memoria, grava nas mesmas propriedades do repositorio de propriedades.
    """

    if settings.repository_backend == "postgres":
        return PostgresPropertyManagerChangeRepository(get_session_factory())

    properties = get_property_repository()
    assert isinstance(properties, InMemoryPropertyRepository)

    return InMemoryPropertyManagerChangeRepository(properties)


def build_property_code_sequence(settings: OrgSettings) -> CodeSequence:
    """No PostgreSQL, a sequence do banco; em memoria, um contador do processo."""

    if settings.repository_backend == "postgres":
        return PostgresCodeSequence(get_session_factory(), PROPERTY_CODE_SEQUENCE_NAME)

    return InMemoryCodeSequence()


def build_sector_code_sequence(settings: OrgSettings) -> CodeSequence:
    """No PostgreSQL, a sequence do banco; em memoria, um contador do processo."""

    if settings.repository_backend == "postgres":
        return PostgresCodeSequence(get_session_factory(), SECTOR_CODE_SEQUENCE_NAME)

    return InMemoryCodeSequence()


def build_job_title_repository(settings: OrgSettings) -> JobTitleRepository:
    """Escolhe o repositorio de cargos pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresJobTitleRepository(get_session_factory())

    return InMemoryJobTitleRepository(history=get_in_memory_history_repository())


def build_job_title_code_sequence(settings: OrgSettings) -> CodeSequence:
    """No PostgreSQL, a sequence do banco; em memoria, um contador do processo."""

    if settings.repository_backend == "postgres":
        return PostgresCodeSequence(get_session_factory(), JOB_TITLE_CODE_SEQUENCE_NAME)

    return InMemoryCodeSequence()


def build_property_type_sector_repository(
    settings: OrgSettings,
    sectors: SectorRepository | None = None,
) -> PropertyTypeSectorRepository:
    """Escolhe o repositorio dos setores por tipo pelo ORG_REPOSITORY_BACKEND.

    Em memoria, o repositorio dos setores por tipo divide a trava com o de setores
    (`sectors`), para que vinculo e inativacao simultaneos nao deixem setor inativo
    vinculado (TASK-ORG-015), e encerra os responsaveis do setor retirado nas
    propriedades do tipo, no mesmo armazenamento da lista do setor (SPEC-009, D7).
    """

    if settings.repository_backend == "postgres":
        return PostgresPropertyTypeSectorRepository(get_session_factory())

    properties = get_property_repository()
    sector_managers = get_property_sector_manager_repository()

    return InMemoryPropertyTypeSectorRepository(
        sectors if isinstance(sectors, InMemorySectorRepository) else None,
        properties=properties if isinstance(properties, InMemoryPropertyRepository) else None,
        sector_managers=sector_managers
        if isinstance(sector_managers, InMemoryPropertySectorManagerRepository)
        else None,
        history=get_in_memory_history_repository(),
    )


@lru_cache
def get_property_sector_manager_repository() -> PropertySectorManagerRepository:
    return build_property_sector_manager_repository(get_org_settings())


def build_property_sector_manager_repository(
    settings: OrgSettings,
) -> PropertySectorManagerRepository:
    """Responsaveis do setor na propriedade (SPEC-009, research D1), pelo
    ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresPropertySectorManagerRepository(get_session_factory())

    return InMemoryPropertySectorManagerRepository(get_in_memory_history_repository())


@lru_cache
def get_sector_repository() -> SectorRepository:
    return build_sector_repository(get_org_settings())


def build_sector_repository(settings: OrgSettings) -> SectorRepository:
    """Escolhe o repositorio de setores pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresSectorRepository(get_session_factory())

    return InMemorySectorRepository(history=get_in_memory_history_repository())


@lru_cache
def get_sector_job_title_repository() -> SectorJobTitleRepository:
    return build_sector_job_title_repository(
        get_org_settings(), get_sector_repository(), get_job_title_repository()
    )


def build_sector_job_title_repository(
    settings: OrgSettings,
    sectors: SectorRepository | None = None,
    job_titles: JobTitleRepository | None = None,
) -> SectorJobTitleRepository:
    """Escolhe o repositorio dos cargos por setor pelo ORG_REPOSITORY_BACKEND.

    Em memoria, o repositorio dos cargos por setor divide a trava com o de setores
    (`sectors`) e confere os cargos (`job_titles`) sob ela, para que vinculo e inativacao
    simultaneos nao deixem setor inativo com cargos novos, como no PostgreSQL.
    """

    if settings.repository_backend == "postgres":
        return PostgresSectorJobTitleRepository(get_session_factory())

    return InMemorySectorJobTitleRepository(
        sectors if isinstance(sectors, InMemorySectorRepository) else None,
        job_titles if isinstance(job_titles, InMemoryJobTitleRepository) else None,
        history=get_in_memory_history_repository(),
    )


@lru_cache
def get_users_api_circuit_breaker() -> CircuitBreaker:
    """Um circuit breaker para todo o Servico de Usuarios, dividido pelos dois clientes."""

    settings = get_org_settings()

    return CircuitBreaker(
        failure_threshold=settings.users_api_circuit_failure_threshold,
        reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
    )


@lru_cache
def get_users_api_client() -> UsersApiLinkCountClient:
    settings = get_org_settings()

    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=get_users_api_circuit_breaker(),
        max_retries=settings.users_api_max_retries,
        service_token=service_token_for(get_service_token_provider(), USERS_AUDIENCE),
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
        cache_ttl_seconds=settings.users_api_link_count_cache_ttl_seconds,
    )


@lru_cache
def get_invitation_cancellation_client() -> UsersApiInvitationCancellationClient:
    """Cliente de `cancelPendingInvitations`, com timeout e circuito proprios (SPEC-010, D10).

    So a resposta usa o timeout longo, o tempo de revogar as senhas temporarias. A conexao e a
    espera por uma livre seguem o das contagens, para nao alongar a transacao aberta (D18).
    """

    settings = get_org_settings()

    return UsersApiInvitationCancellationClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=httpx.Timeout(
                settings.users_api_timeout_seconds,
                read=settings.users_api_cancellation_timeout_seconds,
            ),
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.users_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
        ),
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
        service_token=service_token_for(get_service_token_provider(), USERS_AUDIENCE),
    )


@lru_cache
def get_property_manager_client() -> UsersApiPropertyManagerClient:
    settings = get_org_settings()

    return UsersApiPropertyManagerClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=get_users_api_circuit_breaker(),
        max_retries=settings.users_api_max_retries,
        service_token=service_token_for(get_service_token_provider(), USERS_AUDIENCE),
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
    )


@lru_cache
def get_service_token_provider() -> ServiceTokenProvider | None:
    """Um provedor do token de servico para todo o org-api (ADR-031; TASK-USER-034)."""

    return build_service_token_provider(get_org_settings())


@lru_cache
def get_files_api_circuit_breaker() -> CircuitBreaker:
    """Um circuit breaker para todo o Servico de Arquivos, dividido pelos dois clientes."""

    settings = get_org_settings()

    return CircuitBreaker(
        failure_threshold=settings.files_api_circuit_failure_threshold,
        reset_timeout_seconds=settings.files_api_circuit_reset_seconds,
    )


@lru_cache
def get_files_api_client() -> FilesApiReadUrlClient:
    settings = get_org_settings()

    return FilesApiReadUrlClient(
        client=httpx.Client(
            base_url=settings.files_api_base_url,
            timeout=settings.files_api_timeout_seconds,
        ),
        circuit_breaker=get_files_api_circuit_breaker(),
        max_retries=settings.files_api_max_retries,
        service_token=service_token_for(get_service_token_provider(), FILES_AUDIENCE),
        failure_log=DependencyFailureLog("files-api", env=settings.sura_env),
    )


@lru_cache
def get_files_api_links_client() -> FilesApiPhotoFileLinksClient:
    settings = get_org_settings()

    return FilesApiPhotoFileLinksClient(
        client=httpx.Client(
            base_url=settings.files_api_base_url,
            timeout=settings.files_api_timeout_seconds,
        ),
        circuit_breaker=get_files_api_circuit_breaker(),
        max_retries=settings.files_api_max_retries,
        service_token=service_token_for(get_service_token_provider(), FILES_AUDIENCE),
        failure_log=DependencyFailureLog("files-api", env=settings.sura_env),
    )


@lru_cache
def get_permission_resolver() -> PermissionResolver:
    settings = get_org_settings()

    return AuthApiPermissionResolver(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.auth_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.auth_api_circuit_reset_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
        failure_log=DependencyFailureLog("auth-api", env=settings.sura_env),
    )


def get_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str:
    """Bearer token da requisicao; sem ele, responde 401 sem consultar dependencias."""

    access_token = _extract_bearer_token(authorization)
    if access_token is None:
        raise AccessTokenRejectedError

    return access_token


def get_collaborator_counter(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> CollaboratorCounter:
    """Contador do Servico de Usuarios ligado ao token e a correlacao da requisicao."""

    return client.for_request(access_token, correlation_id)


def get_structure_link_counter(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> StructureLinkCounter:
    """`countStructureUserLinks`: usuarios e convites por setor e por cargo (SPEC-010, D4)."""

    return UsersApiStructureLinkCounter(client, access_token, correlation_id)


def get_sector_link_inspector(
    property_type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    link_counter: Annotated[StructureLinkCounter, Depends(get_structure_link_counter)],
    sector_job_titles: Annotated[
        SectorJobTitleRepository, Depends(get_sector_job_title_repository)
    ],
) -> SectorLinkInspector:
    return PropertyTypeSectorLinkInspector(
        property_type_sectors, link_counter, sector_job_titles
    )


def get_photo_url_resolver(
    client: Annotated[FilesApiReadUrlClient, Depends(get_files_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> PhotoUrlResolver:
    """Resolvedor da foto no Servico de Arquivos, ligado ao token e a correlacao."""

    return client.for_request(access_token, correlation_id)


def get_photo_file_links(
    client: Annotated[FilesApiPhotoFileLinksClient, Depends(get_files_api_links_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> PhotoFileLinks:
    """Vinculos da foto no Servico de Arquivos, ligados ao token e a correlacao (TASK-ORG-022)."""

    return client.for_request(access_token, correlation_id)


def get_property_job_titles_reader(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> PropertyJobTitlesReader:
    """Cargos por propriedade do Servico de Usuarios, para o `jobTitlesCount` (TASK-ORG-010)."""

    return client.job_titles_for_request(access_token, correlation_id)


def get_property_user_links(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> PropertyUserLinks:
    """Vinculos de colaboradores do Servico de Usuarios, para `listPropertyLinkedUsers`."""

    return client.user_links_for_request(access_token, correlation_id)


def get_invitation_cancellations(
    client: Annotated[
        UsersApiInvitationCancellationClient, Depends(get_invitation_cancellation_client)
    ],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> InvitationCancellations:
    """Cancelamento dos convites ao concluir uma inativacao ou uma retirada (SPEC-010, D1)."""

    return InvitationCancellations(
        canceller=client.for_request(access_token, correlation_id),
        audit_trail=audit_trail,
        failure_log=StructuredCancellationFailureLog(env=get_org_settings().sura_env),
    )


def get_sector_link_counter(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SectorLinkCounter:
    """`countSectorUserLinks`, com o token de quem faz a requisicao (TASK-USER-012)."""

    return client.sector_counter_for_request(access_token, correlation_id)


def get_collaborator_aggregates(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> CollaboratorAggregates:
    """Contagens e previas do Servico de Usuarios, da requisicao (SPEC-011)."""

    return client.aggregates_for_request(access_token, correlation_id)


def get_property_service(
    repository: Annotated[PropertyRepository, Depends(get_property_repository)],
    code_sequence: Annotated[CodeSequence, Depends(get_property_code_sequence)],
    collaborator_counter: Annotated[CollaboratorCounter, Depends(get_collaborator_counter)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    photo_url_resolver: Annotated[PhotoUrlResolver, Depends(get_photo_url_resolver)],
    photo_file_links: Annotated[PhotoFileLinks, Depends(get_photo_file_links)],
    job_titles_reader: Annotated[
        PropertyJobTitlesReader, Depends(get_property_job_titles_reader)
    ],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
    user_lookup: Annotated[UserLookup, Depends(get_user_lookup)],
    type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    user_links: Annotated[PropertyUserLinks, Depends(get_property_user_links)],
    official_links: Annotated[OfficialLinkReader, Depends(get_official_link_reader)],
    cancellations: Annotated[InvitationCancellations, Depends(get_invitation_cancellations)],
    sector_link_counter: Annotated[SectorLinkCounter, Depends(get_sector_link_counter)],
    sector_managers: Annotated[
        PropertySectorManagerRepository, Depends(get_property_sector_manager_repository)
    ],
    aggregates: Annotated[CollaboratorAggregates, Depends(get_collaborator_aggregates)],
) -> PropertyService:
    return PropertyService(
        repository=repository,
        code_sequence=code_sequence,
        collaborator_counter=collaborator_counter,
        audit_trail=audit_trail,
        history_recorder=history_recorder,
        photo_url_resolver=photo_url_resolver,
        photo_file_links=photo_file_links,
        job_titles_reader=job_titles_reader,
        job_titles=job_titles,
        user_lookup=user_lookup,
        type_sectors=type_sectors,
        sector_catalog=RepositorySectorCatalog(sectors),
        user_links=user_links,
        official_links=official_links,
        aggregates=aggregates,
        cancellations=cancellations,
        sector_link_counter=sector_link_counter,
        sector_managers=sector_managers,
    )


@lru_cache
def get_official_link_client() -> UsersApiOfficialLinkClient:
    settings = get_org_settings()

    return UsersApiOfficialLinkClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=get_users_api_circuit_breaker(),
        max_retries=settings.users_api_max_retries,
        service_token=service_token_for(get_service_token_provider(), USERS_AUDIENCE),
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
    )


def get_official_link_reader(
    client: Annotated[UsersApiOfficialLinkClient, Depends(get_official_link_client)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> OfficialLinkReader:
    """Vinculo oficial de quem faz a requisicao, para o alcance do escopo (SPEC-020, D1).

    So e consultado quando a permissao exigida veio apenas com escopo.
    """

    return client.for_request(correlation_id)


def get_history_service(
    history: Annotated[HistoryReader, Depends(get_history_reader)],
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
    official_links: Annotated[OfficialLinkReader, Depends(get_official_link_reader)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> HistoryService:
    """Consulta e exportacao do historico (SPEC-012)."""

    return HistoryService(
        history=history,
        properties=properties,
        sectors=sectors,
        type_sectors=type_sectors,
        job_titles=job_titles,
        official_links=official_links,
        audit_trail=audit_trail,
        export_max_items=get_org_settings().history_export_max_items,
    )


def get_property_manager_directory(
    client: Annotated[UsersApiPropertyManagerClient, Depends(get_property_manager_client)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> PropertyManagerDirectory:
    """Busca dos candidatos a responsavel, sem o token de quem chama (TASK-ORG-020, D1)."""

    return client.for_request(correlation_id)


@lru_cache
def get_user_lookup_client() -> UsersApiUserLookupClient:
    settings = get_org_settings()

    return UsersApiUserLookupClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=get_users_api_circuit_breaker(),
        max_retries=settings.users_api_max_retries,
        service_token=service_token_for(get_service_token_provider(), USERS_AUDIENCE),
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
    )


def get_user_lookup(
    client: Annotated[UsersApiUserLookupClient, Depends(get_user_lookup_client)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> UserLookup:
    """`lookupUsersByIds`: conferencia dos responsaveis no cadastro, na edicao e na
    reativacao e nomes na leitura (SPEC-013, research D3 e D4), sem o token de quem chama.
    """

    return client.for_request(correlation_id)


@lru_cache
def get_history_names_client() -> UsersApiUserLookupClient:
    """`lookupUsersByIds` para os nomes gravados no historico (SPEC-012, D3).

    Uma tentativa, com limite proprio e circuit breaker proprio: com o do Servico de
    Usuarios, as demoras do historico abririam o circuito, e a troca de responsaveis, que
    depende daquela resposta, passaria a responder 503.
    """

    settings = get_org_settings()

    return UsersApiUserLookupClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.history_names_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.users_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
        ),
        max_retries=0,
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
    )


def get_history_recorder(
    client: Annotated[UsersApiUserLookupClient, Depends(get_history_names_client)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> HistoryRecorder:
    """Registrador do historico, com a consulta de nomes ligada a correlacao (SPEC-012)."""

    return HistoryRecorder(client.for_request(correlation_id))


@lru_cache
def get_company_provider() -> BrasilApiCompanyProvider:
    """BrasilAPI real, sem cache nem limite proprio (ADR-033, TASK-ORG-054).

    Nao ha implementacao simulada selecionavel por configuracao: os testes trocam esta
    dependencia por um duble do transporte HTTP, e nenhum ambiente a escolhe (limite 1 do
    ADR-021). O circuito e do processo, compartilhado por todas as requisicoes.
    """

    settings = get_org_settings()

    return BrasilApiCompanyProvider(
        client=httpx.Client(
            base_url=settings.brasilapi_base_url,
            timeout=settings.brasilapi_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.brasilapi_circuit_failure_threshold,
            reset_timeout_seconds=settings.brasilapi_circuit_reset_seconds,
        ),
        max_retries=settings.brasilapi_max_retries,
        failure_log=DependencyFailureLog("brasilapi", env=settings.sura_env),
    )


def get_company_lookup_service(
    provider: Annotated[BrasilApiCompanyProvider, Depends(get_company_provider)],
) -> CompanyLookupService:
    return CompanyLookupService(provider=provider)


@lru_cache
def get_address_provider() -> ViaCepAddressProvider:
    """ViaCEP real, sem cache nem limite proprio (ADR-027; SPEC-005, D4).

    Como a BrasilAPI, nao ha implementacao simulada selecionavel por configuracao: os testes
    trocam esta dependencia por um duble do transporte HTTP (limite 1 do ADR-021). O circuito
    e do processo, compartilhado por todas as requisicoes.
    """

    settings = get_org_settings()

    return ViaCepAddressProvider(
        client=httpx.Client(
            base_url=settings.viacep_base_url,
            timeout=settings.viacep_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.viacep_circuit_failure_threshold,
            reset_timeout_seconds=settings.viacep_circuit_reset_seconds,
        ),
        max_retries=settings.viacep_max_retries,
        failure_log=DependencyFailureLog("viacep", env=settings.sura_env),
    )


def get_address_lookup_service(
    provider: Annotated[ViaCepAddressProvider, Depends(get_address_provider)],
) -> AddressLookupService:
    return AddressLookupService(provider=provider)


def get_property_form_service(
    manager_directory: Annotated[
        PropertyManagerDirectory, Depends(get_property_manager_directory)
    ],
    official_links: Annotated[OfficialLinkReader, Depends(get_official_link_reader)],
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
) -> PropertyFormService:
    return PropertyFormService(
        manager_directory=manager_directory,
        official_links=official_links,
        link_names=OfficialLinkNameResolver(properties, job_titles),
    )


def get_user_manager_change_service(
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    changes: Annotated[
        PropertyManagerChangeRepository, Depends(get_property_manager_change_repository)
    ],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    sector_managers: Annotated[
        PropertySectorManagerRepository, Depends(get_property_sector_manager_repository)
    ],
) -> UserManagerChangeService:
    """`checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` (SPEC-013), com a
    saida do usuario das listas de responsaveis do setor (SPEC-009, research D3)."""

    return UserManagerChangeService(
        properties=properties,
        changes=changes,
        audit_trail=audit_trail,
        history_recorder=history_recorder,
        sector_managers=sector_managers,
    )


def get_job_title_service(
    repository: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
    code_sequence: Annotated[CodeSequence, Depends(get_job_title_code_sequence)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    sector_job_titles: Annotated[
        SectorJobTitleRepository, Depends(get_sector_job_title_repository)
    ],
    aggregates: Annotated[CollaboratorAggregates, Depends(get_collaborator_aggregates)],
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    link_counter: Annotated[StructureLinkCounter, Depends(get_structure_link_counter)],
    cancellations: Annotated[InvitationCancellations, Depends(get_invitation_cancellations)],
) -> JobTitleService:
    # O uso do cargo vem das listas de cargos dos setores (TASK-ORG-010) e, para os ocupantes
    # e os convites pendentes, do Servico de Usuarios (SPEC-010).
    return JobTitleService(
        repository=repository,
        code_sequence=code_sequence,
        audit_trail=audit_trail,
        history_recorder=history_recorder,
        usage_inspector=SectorListJobTitleUsageInspector(sector_job_titles, link_counter),
        sector_job_titles=sector_job_titles,
        aggregates=aggregates,
        properties=properties,
        cancellations=cancellations,
    )


def get_structure_lookup_queries(
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
) -> StructureLookupQueries:
    """Consultas internas por identificador, para o Servico de Chat (SPEC-022)."""

    return StructureLookupQueries(properties=properties, job_titles=job_titles)


def get_files_structure_queries(
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    sector_managers: Annotated[
        PropertySectorManagerRepository, Depends(get_property_sector_manager_repository)
    ],
) -> FilesStructureQueries:
    """Consultas internas do Servico de Arquivos para o acesso as pastas (SPEC-002)."""

    return FilesStructureQueries(
        properties=properties,
        sectors=sectors,
        type_sectors=type_sectors,
        sector_managers=sector_managers,
    )


def get_organizational_manager_queries(
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    sector_managers: Annotated[
        PropertySectorManagerRepository, Depends(get_property_sector_manager_repository)
    ],
    type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
) -> OrganizationalManagerQueries:
    """Gestor organizacional e unidades do gestor, para o Servico de Gerenciamento de
    Tarefas (SPEC-035 e SPEC-038)."""

    return OrganizationalManagerQueries(
        properties=properties,
        sector_managers=sector_managers,
        type_sectors=type_sectors,
        sectors=sectors,
    )


def get_active_structure_tree_queries(
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    property_type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    sector_job_titles: Annotated[
        SectorJobTitleRepository, Depends(get_sector_job_title_repository)
    ],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
) -> ActiveStructureTreeQueries:
    """Estrutura ativa, para o Servico de Usuarios montar as opcoes (SPEC-019)."""

    return ActiveStructureTreeQueries(
        properties=properties,
        property_type_sectors=property_type_sectors,
        sectors=sectors,
        sector_job_titles=sector_job_titles,
        job_titles=job_titles,
    )


def get_sector_collaborator_counter(
    # Os repositorios de propriedades tambem respondem `list_by_type` (`PropertiesOfType`).
    properties: Annotated[PropertiesOfType, Depends(get_property_repository)],
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SectorCollaboratorCounter:
    """`collaboratorsCount` dos setores pelo Servico de Usuarios (TASK-ORG-026)."""

    return UsersApiSectorCollaboratorCounter(
        properties=properties,
        counter=client.sector_counter_for_request(access_token, correlation_id),
    )


def get_sector_service(
    repository: Annotated[SectorRepository, Depends(get_sector_repository)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    link_inspector: Annotated[SectorLinkInspector, Depends(get_sector_link_inspector)],
    property_type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    # Os repositorios de propriedades tambem respondem `count_by_type` (`PropertyCounter`).
    property_counter: Annotated[PropertyCounter, Depends(get_property_repository)],
    code_sequence: Annotated[CodeSequence, Depends(get_sector_code_sequence)],
    collaborator_counter: Annotated[
        SectorCollaboratorCounter, Depends(get_sector_collaborator_counter)
    ],
    cancellations: Annotated[InvitationCancellations, Depends(get_invitation_cancellations)],
) -> SectorService:
    return SectorService(
        repository=repository,
        audit_trail=audit_trail,
        history_recorder=history_recorder,
        link_inspector=link_inspector,
        property_type_sectors=property_type_sectors,
        property_counter=property_counter,
        code_sequence=code_sequence,
        collaborator_counter=collaborator_counter,
        cancellations=cancellations,
    )


def get_sector_catalog(
    repository: Annotated[SectorRepository, Depends(get_sector_repository)],
) -> SectorCatalog:
    """Setores do cadastro de setores, para o vinculo por tipo (TASK-ORG-015)."""

    return RepositorySectorCatalog(repository)


def get_property_type_sector_inspector(
    # Os repositorios de propriedades tambem respondem `list_by_type` (`PropertiesOfType`).
    properties: Annotated[PropertiesOfType, Depends(get_property_repository)],
    sector_catalog: Annotated[SectorCatalog, Depends(get_sector_catalog)],
    counter: Annotated[SectorLinkCounter, Depends(get_sector_link_counter)],
) -> PropertyTypeSectorInspector:
    """Retirada de setor do tipo conferida no Servico de Usuarios (TASK-USER-012)."""

    return UsersApiPropertyTypeSectorInspector(
        properties=properties, sector_catalog=sector_catalog, counter=counter
    )


def get_property_type_sector_service(
    repository: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    sector_catalog: Annotated[SectorCatalog, Depends(get_sector_catalog)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    inspector: Annotated[
        PropertyTypeSectorInspector, Depends(get_property_type_sector_inspector)
    ],
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    cancellations: Annotated[InvitationCancellations, Depends(get_invitation_cancellations)],
) -> PropertyTypeSectorService:
    return PropertyTypeSectorService(
        repository=repository,
        sector_catalog=sector_catalog,
        audit_trail=audit_trail,
        history_recorder=history_recorder,
        inspector=inspector,
        properties=properties,
        cancellations=cancellations,
    )


def get_property_sector_service(
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    sector_managers: Annotated[
        PropertySectorManagerRepository, Depends(get_property_sector_manager_repository)
    ],
    sector_job_titles: Annotated[
        SectorJobTitleRepository, Depends(get_sector_job_title_repository)
    ],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    link_counter: Annotated[SectorLinkCounter, Depends(get_sector_link_counter)],
    user_lookup: Annotated[UserLookup, Depends(get_user_lookup)],
    official_links: Annotated[OfficialLinkReader, Depends(get_official_link_reader)],
) -> PropertySectorService:
    """Setor dentro da propriedade e troca dos responsaveis dele (SPEC-009)."""

    return PropertySectorService(
        properties=properties,
        sectors=sectors,
        type_sectors=type_sectors,
        sector_managers=sector_managers,
        sector_job_titles=sector_job_titles,
        job_titles=job_titles,
        audit_trail=audit_trail,
        history_recorder=history_recorder,
        link_counter=link_counter,
        user_lookup=user_lookup,
        official_links=official_links,
    )


def get_sector_property_management_service(
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    type_sectors: Annotated[
        PropertyTypeSectorRepository, Depends(get_property_type_sector_repository)
    ],
    properties: Annotated[PropertyRepository, Depends(get_property_repository)],
    sector_managers: Annotated[
        PropertySectorManagerRepository, Depends(get_property_sector_manager_repository)
    ],
    link_counter: Annotated[SectorLinkCounter, Depends(get_sector_link_counter)],
    user_lookup: Annotated[UserLookup, Depends(get_user_lookup)],
    official_links: Annotated[OfficialLinkReader, Depends(get_official_link_reader)],
) -> SectorPropertyManagementService:
    """Bloco "Gestao por unidade" do detalhe do setor (SPEC-011)."""

    return SectorPropertyManagementService(
        sectors=sectors,
        type_sectors=type_sectors,
        properties=properties,
        sector_managers=sector_managers,
        link_counter=link_counter,
        user_lookup=user_lookup,
        official_links=official_links,
    )


def get_sector_job_title_service(
    repository: Annotated[SectorJobTitleRepository, Depends(get_sector_job_title_repository)],
    sectors: Annotated[SectorRepository, Depends(get_sector_repository)],
    job_titles: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    link_counter: Annotated[StructureLinkCounter, Depends(get_structure_link_counter)],
    cancellations: Annotated[InvitationCancellations, Depends(get_invitation_cancellations)],
    history_recorder: Annotated[HistoryRecorder, Depends(get_history_recorder)],
    aggregates: Annotated[CollaboratorAggregates, Depends(get_collaborator_aggregates)],
) -> SectorJobTitleService:
    return SectorJobTitleService(
        repository=repository,
        sectors=sectors,
        job_titles=job_titles,
        audit_trail=audit_trail,
        link_counter=link_counter,
        cancellations=cancellations,
        history_recorder=history_recorder,
        aggregates=aggregates,
    )


# O identificador vem do cliente e vai para a auditoria e para as dependencias. Fora
# de 128 caracteres ou com caracteres inesperados, e substituido.
CORRELATION_ID_MAX_LENGTH = 128
_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]+$")
# Onde `get_principal` deixa quem chamou, para a auditoria do 403 (TASK-AUTH-028).
PRINCIPAL_STATE = "principal"


def get_correlation_id(
    correlation_id: Annotated[str | None, Header(alias=CORRELATION_ID_HEADER)] = None,
) -> str:
    """Usa o X-Correlation-ID recebido quando valido; senao, gera um novo."""

    normalized = get_or_create_correlation_id(correlation_id)
    if len(normalized) > CORRELATION_ID_MAX_LENGTH or not _CORRELATION_ID_PATTERN.fullmatch(
        normalized
    ):
        return generate_correlation_id()

    return normalized


def get_principal(
    request: Request,
    resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    access_token: Annotated[str, Depends(get_access_token)],
) -> Principal:
    """Resolve o usuario autenticado pela Auth API (ADR-007).

    Fica na requisicao para o evento do 403 identificar o usuario (TASK-AUTH-028).
    """

    principal = resolver.resolve(access_token, correlation_id)
    setattr(request.state, PRINCIPAL_STATE, principal)

    return principal


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
