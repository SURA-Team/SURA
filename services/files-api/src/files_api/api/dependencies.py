"""Dependencias FastAPI do files-api: configuracao, adaptadores, servico e usuario."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Annotated, Any

import httpx
from fastapi import Depends, Header
from sqlalchemy.orm import Session, sessionmaker
from sura_common.tracing import (
    CORRELATION_ID_HEADER,
    generate_correlation_id,
    get_or_create_correlation_id,
)

from files_api.application.file_contents import FileContents
from files_api.application.file_link_service import FileLinkService
from files_api.application.file_notifications import notification_events
from files_api.application.file_query_service import FileQueryService
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.file_search_service import FileSearchService
from files_api.application.file_service import FileService
from files_api.application.file_uploader_options import FileUploaderOptions
from files_api.application.notification_outbox import NotificationOutboxDispatcher
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.malware_scanner import MalwareScanner
from files_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from files_api.application.ports.object_storage import ObjectStorage
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from files_api.application.ports.read_url_signer import ReadUrlSigner
from files_api.application.ports.security_event_log import SecurityEventLog
from files_api.application.ports.upload_url_signer import UploadUrlSigner
from files_api.application.ports.user_directory import UserDirectory
from files_api.application.quarantine import QuarantineVerification
from files_api.application.upload_completion import (
    ImmediateVerification,
    UploadCompletion,
    UploadEventLog,
)
from files_api.domain.permissions import Principal
from files_api.domain.upload_policy import UploadPolicy
from files_api.infrastructure.audit import StructuredLogSecurityEventLog
from files_api.infrastructure.clients import (
    AuthApiPermissionResolver,
    CircuitBreaker,
    UsersApiLookupClient,
)
from files_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from files_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from files_api.infrastructure.clients.service_token import build_service_token_provider
from files_api.infrastructure.clients.users_api_lookup import USERS_LOOKUP_FAILED
from files_api.infrastructure.content_validators import default_content_validators
from files_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.immediate_notification_publisher import (
    ImmediateNotificationPublisher,
)
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    PostgresFileRepository,
    PostgresNotificationOutbox,
)
from files_api.infrastructure.scanning import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
    UnconfiguredMalwareScanner,
)
from files_api.infrastructure.storage import (
    S3ObjectStorage,
    S3ReadUrlSigner,
    S3UploadUrlSigner,
    create_s3_client,
)
from files_api.infrastructure.upload_event_log import StructuredUploadEventLog
from files_api.settings import (
    SCAN_BACKEND_SIMULATED,
    FilesSettings,
    load_files_settings,
)


@lru_cache
def get_files_settings() -> FilesSettings:
    return load_files_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return create_session_factory(create_database_engine(get_files_settings().database_url))


@lru_cache
def get_file_repository() -> FileRepository:
    return build_file_repository(get_files_settings())


def build_file_repository(settings: FilesSettings) -> FileRepository:
    """Escolhe o repositorio de arquivos pelo FILES_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        # A transicao da quarentena grava o pedido de envio dos avisos (SPEC-040, D17).
        return PostgresFileRepository(get_session_factory(), notifications=notification_events)

    return InMemoryFileRepository()


def build_notification_outbox_dispatcher(settings: FilesSettings) -> NotificationOutboxDispatcher:
    """Publicacao dos pedidos de envio de avisos (SPEC-040, D3)."""

    return NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(get_session_factory()),
        publisher=build_notifications_publisher(settings),
    )


def build_immediate_notifications(
    settings: FilesSettings,
) -> ImmediateNotificationPublishing | None:
    """Publicacao logo depois da mudanca; sem banco, nao ha pedido de envio nem aviso."""

    if settings.repository_backend != "postgres":
        return None
    return ImmediateNotificationPublisher(
        build_notification_outbox_dispatcher(settings), env=settings.sura_env
    )


@lru_cache
def get_upload_url_signer() -> UploadUrlSigner:
    return build_upload_url_signer(get_files_settings())


def build_upload_url_signer(settings: FilesSettings) -> UploadUrlSigner:
    """Assinador da URL de escrita, com o endereco que o cliente vai abrir.

    O envio cai no bucket de quarentena: so o conteudo aprovado chega ao bucket de
    arquivos liberados (ADR-023).
    """

    if not settings.s3_quarantine_bucket:
        raise ValueError("S3_BUCKET_QUARENTENA deve ser informado para emitir URLs de escrita.")

    return S3UploadUrlSigner(
        s3_client=_s3_client(settings, settings.s3_public_endpoint_url),
        bucket=settings.s3_quarantine_bucket,
        expires_in_seconds=settings.upload_url_ttl_seconds,
    )


@lru_cache
def get_read_url_signer() -> ReadUrlSigner:
    return build_read_url_signer(get_files_settings())


def build_read_url_signer(settings: FilesSettings) -> ReadUrlSigner:
    """Assinador da URL de leitura, com o endereco que o cliente vai abrir."""

    if not settings.s3_bucket:
        raise ValueError("S3_BUCKET_ARQUIVOS deve ser informado para emitir URLs de leitura.")

    return S3ReadUrlSigner(
        s3_client=_s3_client(settings, settings.s3_public_endpoint_url),
        bucket=settings.s3_bucket,
    )


def build_released_storage(settings: FilesSettings) -> ObjectStorage:
    """Bucket dos arquivos liberados, pelo endereco interno das rotinas do servico."""

    if not settings.s3_bucket:
        raise ValueError("S3_BUCKET_ARQUIVOS deve ser informado para acessar o armazenamento.")

    return S3ObjectStorage(
        s3_client=_s3_client(settings, settings.s3_endpoint_url),
        bucket=settings.s3_bucket,
    )


def build_quarantine_storage(settings: FilesSettings) -> ObjectStorage:
    """Bucket de quarentena, pelo endereco interno das rotinas do servico."""

    if not settings.s3_quarantine_bucket:
        raise ValueError("S3_BUCKET_QUARENTENA deve ser informado para acessar a quarentena.")

    return S3ObjectStorage(
        s3_client=_s3_client(settings, settings.s3_endpoint_url),
        bucket=settings.s3_quarantine_bucket,
    )


def build_file_contents(settings: FilesSettings) -> FileContents:
    """Conteudo dos arquivos nos dois buckets, para as rotinas do servico."""

    return FileContents(
        quarantine=build_quarantine_storage(settings),
        released=build_released_storage(settings),
    )


def build_malware_scanner(settings: FilesSettings) -> MalwareScanner:
    """Implementacao da varredura escolhida por FILES_SCAN_BACKEND (ADR-021).

    A configuracao ja recusa a simulada fora de `local` e `test`. Sem implementacao
    configurada, nenhum arquivo e liberado (ADR-023).
    """

    if settings.scan_backend == SCAN_BACKEND_SIMULATED:
        return SimulatedMalwareScanner(SimulatedScanResult(settings.simulated_scan_result))
    return UnconfiguredMalwareScanner()


def build_security_event_log(settings: FilesSettings) -> SecurityEventLog:
    return StructuredLogSecurityEventLog(env=settings.sura_env)


def build_quarantine_verification(
    settings: FilesSettings,
    repository: FileRepository,
) -> QuarantineVerification:
    return QuarantineVerification(
        repository=repository,
        contents=build_file_contents(settings),
        validators=default_content_validators(),
        scanner=build_malware_scanner(settings),
        security_events=build_security_event_log(settings),
        notifications=build_immediate_notifications(settings),
    )


def build_upload_policy(settings: FilesSettings) -> UploadPolicy:
    """Documento e audio so com varredura configurada (ADR-053, item 2; SPEC-001, R4)."""

    return UploadPolicy(scan_configured=bool(settings.scan_backend))


@lru_cache
def get_upload_policy() -> UploadPolicy:
    return build_upload_policy(get_files_settings())


@lru_cache
def get_upload_event_log() -> UploadEventLog:
    return StructuredUploadEventLog(env=get_files_settings().sura_env)


@lru_cache
def get_quarantine_storage() -> ObjectStorage:
    return build_quarantine_storage(get_files_settings())


@lru_cache
def get_immediate_verification() -> ImmediateVerification:
    """Verificacao depois da resposta de `completeFileUpload`, no mesmo processo (R1)."""

    settings = get_files_settings()
    return ImmediateVerification(
        verification=build_quarantine_verification(settings, get_file_repository()),
        events=get_upload_event_log(),
    )


def _s3_client(settings: FilesSettings, endpoint_url: str) -> Any:
    return create_s3_client(
        endpoint_url=endpoint_url,
        region=settings.s3_region,
        access_key_id=settings.s3_access_key_id,
        secret_access_key=settings.s3_secret_access_key,
    )


@lru_cache
def get_permission_resolver() -> PermissionResolver:
    settings = get_files_settings()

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


def get_file_service(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    upload_url_signer: Annotated[UploadUrlSigner, Depends(get_upload_url_signer)],
    policy: Annotated[UploadPolicy, Depends(get_upload_policy)],
) -> FileService:
    return FileService(repository=repository, upload_url_signer=upload_url_signer, policy=policy)


def get_upload_completion(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    quarantine: Annotated[ObjectStorage, Depends(get_quarantine_storage)],
    events: Annotated[UploadEventLog, Depends(get_upload_event_log)],
) -> UploadCompletion:
    return UploadCompletion(repository=repository, quarantine=quarantine, events=events)


@lru_cache
def get_user_directory() -> UserDirectory:
    return build_user_directory(get_files_settings())


def build_user_directory(settings: FilesSettings) -> UserDirectory:
    """Nomes de quem enviou, pelo Servico de Usuarios com o token de servico (R6)."""

    return UsersApiLookupClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.users_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
        ),
        max_retries=settings.users_api_max_retries,
        failure_log=DependencyFailureLog(
            "users-api", env=settings.sura_env, event_type=USERS_LOOKUP_FAILED
        ),
        service_tokens=build_service_token_provider(settings),
    )


def get_file_query_service(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
) -> FileQueryService:
    return FileQueryService(repository=repository, users=users)


def get_file_search_service(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
) -> FileSearchService:
    return FileSearchService(repository=repository, users=users)


def get_file_uploader_options(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
) -> FileUploaderOptions:
    return FileUploaderOptions(repository=repository, users=users)


def get_file_read_url_service(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    read_url_signer: Annotated[ReadUrlSigner, Depends(get_read_url_signer)],
) -> FileReadUrlService:
    return FileReadUrlService(repository=repository, read_url_signer=read_url_signer)


def get_file_link_service(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
) -> FileLinkService:
    return FileLinkService(repository=repository)


def get_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str:
    """Bearer token da requisicao; sem ele, responde 401 sem consultar dependencias."""

    access_token = extract_bearer_token(authorization)
    if access_token is None:
        raise AccessTokenRejectedError

    return access_token


# O identificador vem do cliente e vai para os logs e para as dependencias. Fora de
# 128 caracteres ou com caracteres inesperados, e substituido.
CORRELATION_ID_MAX_LENGTH = 128
_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]+$")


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
    resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    access_token: Annotated[str, Depends(get_access_token)],
) -> Principal:
    """Resolve o usuario autenticado pela Auth API (ADR-007)."""

    return resolver.resolve(access_token, correlation_id)


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
