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

from files_api.application.file_link_service import FileLinkService
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.file_service import FileService
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.object_storage import ObjectStorage
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from files_api.application.ports.read_url_signer import ReadUrlSigner
from files_api.application.ports.upload_url_signer import UploadUrlSigner
from files_api.domain.permissions import Principal
from files_api.infrastructure.clients import AuthApiPermissionResolver, CircuitBreaker
from files_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from files_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    PostgresFileRepository,
)
from files_api.infrastructure.storage import (
    S3ObjectStorage,
    S3ReadUrlSigner,
    S3UploadUrlSigner,
    create_s3_client,
)
from files_api.settings import FilesSettings, load_files_settings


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
        return PostgresFileRepository(get_session_factory())

    return InMemoryFileRepository()


@lru_cache
def get_upload_url_signer() -> UploadUrlSigner:
    return build_upload_url_signer(get_files_settings())


def build_upload_url_signer(settings: FilesSettings) -> UploadUrlSigner:
    """Assinador da URL de escrita, com o endereco que o cliente vai abrir."""

    if not settings.s3_bucket:
        raise ValueError("S3_BUCKET_ARQUIVOS deve ser informado para emitir URLs de escrita.")

    return S3UploadUrlSigner(
        s3_client=_s3_client(settings, settings.s3_public_endpoint_url),
        bucket=settings.s3_bucket,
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


def build_object_storage(settings: FilesSettings) -> ObjectStorage:
    """Acesso aos objetos pelo endereco interno, usado pelas rotinas do servico."""

    if not settings.s3_bucket:
        raise ValueError("S3_BUCKET_ARQUIVOS deve ser informado para acessar o armazenamento.")

    return S3ObjectStorage(
        s3_client=_s3_client(settings, settings.s3_endpoint_url),
        bucket=settings.s3_bucket,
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
) -> FileService:
    return FileService(repository=repository, upload_url_signer=upload_url_signer)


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

    access_token = _extract_bearer_token(authorization)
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


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
