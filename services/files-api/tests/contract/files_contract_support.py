from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from fastapi.testclient import TestClient

from files_api.api.dependencies import (
    get_file_repository,
    get_permission_resolver,
    get_read_url_signer,
    get_upload_url_signer,
)
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.infrastructure.storage import (
    S3ReadUrlSigner,
    S3UploadUrlSigner,
    create_s3_client,
)
from files_api.main import app

UPLOADER_TOKEN = "token-envio"
READER_TOKEN = "token-leitura"
SCOPED_TOKEN = "token-escopo"
SCOPED_READER_TOKEN = "token-leitura-com-escopo"
CREATE_ONLY_TOKEN = "token-so-envio"
NO_SUBJECT_TOKEN = "token-sem-sub"
INVALID_TOKEN = "token-invalido"
UNAVAILABLE_TOKEN = "token-indisponivel"
PASSWORD_CHANGE_TOKEN = "token-senha-temporaria"

UPLOADER_ID = "user-10"
BUCKET = "sura-arquivos-teste"
STORAGE_ENDPOINT = "http://localhost:9000"
UPLOAD_URL_TTL_SECONDS = 600
SIGNED_AT = datetime(2026, 10, 6, 12, 55, tzinfo=UTC)


@dataclass
class ContractPermissionResolver:
    """Substitui a Auth API: cada token representa um cenario de autorizacao."""

    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        self.calls.append((access_token, correlation_id))

        if access_token == INVALID_TOKEN:
            raise AccessTokenRejectedError
        if access_token == UNAVAILABLE_TOKEN:
            raise PermissionResolutionUnavailableError
        if access_token == PASSWORD_CHANGE_TOKEN:
            raise PasswordChangeRequiredError
        if access_token == UPLOADER_TOKEN:
            return _principal(UPLOADER_ID, FILES_CREATE, FILES_READ)
        if access_token == READER_TOKEN:
            return _principal("reader-1", FILES_READ)
        if access_token == SCOPED_TOKEN:
            return Principal(
                user_id="scoped-1",
                permissions=(GrantedPermission(FILES_CREATE, scope="self"),),
            )
        if access_token == SCOPED_READER_TOKEN:
            return Principal(
                user_id="scoped-reader-1",
                permissions=(GrantedPermission(FILES_READ, scope="self"),),
            )
        if access_token == CREATE_ONLY_TOKEN:
            return _principal("creator-1", FILES_CREATE)
        if access_token == NO_SUBJECT_TOKEN:
            return _principal(None, FILES_CREATE)

        raise AccessTokenRejectedError


@dataclass
class ContractContext:
    client: TestClient
    resolver: ContractPermissionResolver
    repository: InMemoryFileRepository

    def headers(self, token: str = UPLOADER_TOKEN) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def create(self, token: str = UPLOADER_TOKEN, **overrides: Any) -> Any:
        return self.client.post(
            "/api/v1/files",
            json=create_file_body(**overrides),
            headers=self.headers(token),
        )

    def read_url(self, file_id: str, token: str | None = READER_TOKEN) -> Any:
        return self.client.get(
            f"/api/v1/files/{file_id}/read-url",
            headers=self.headers(token) if token else {},
        )

    def get_file(self, file_id: str, token: str | None = READER_TOKEN) -> Any:
        return self.client.get(
            f"/api/v1/files/{file_id}",
            headers=self.headers(token) if token else {},
        )

    def search(self, token: str | None = READER_TOKEN, **params: Any) -> Any:
        return self.client.get(
            "/api/v1/files",
            params=params,
            headers=self.headers(token) if token else {},
        )

    def preview_url(self, file_id: str, token: str | None = READER_TOKEN) -> Any:
        return self.client.get(
            f"/api/v1/files/{file_id}/preview-url",
            headers=self.headers(token) if token else {},
        )

    def link(
        self,
        file_id: str,
        resource_type: str = "property",
        resource_id: str = "prop-1",
        token: str | None = READER_TOKEN,
        method: str = "PUT",
    ) -> Any:
        return self.client.request(
            method,
            f"/api/v1/files/{file_id}/links/{resource_type}/{resource_id}",
            headers=self.headers(token) if token else {},
        )

    def unlink(self, file_id: str, **kwargs: Any) -> Any:
        return self.link(file_id, method="DELETE", **kwargs)


def create_file_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": "Fachada da unidade Curitiba.jpg",
        "contentType": "image/jpeg",
        "sizeBytes": 2457600,
    }
    body.update(overrides)
    return {key: value for key, value in body.items() if value is not _OMIT}


_OMIT = object()


def omit() -> Any:
    """Marca um campo para ser retirado do corpo."""

    return _OMIT


def _principal(user_id: str | None, *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


def contract_context() -> Iterator[ContractContext]:
    resolver = ContractPermissionResolver()
    repository = InMemoryFileRepository()
    # Assinadores reais, calculados localmente: as URLs tem o formato que o cliente
    # recebe.
    s3_client = create_s3_client(
        endpoint_url=STORAGE_ENDPOINT,
        region="us-east-1",
        access_key_id="chave-de-teste",
        secret_access_key="segredo-de-teste",
    )
    signer = S3UploadUrlSigner(
        s3_client=s3_client,
        bucket=BUCKET,
        expires_in_seconds=UPLOAD_URL_TTL_SECONDS,
        clock=lambda: SIGNED_AT,
    )
    read_signer = S3ReadUrlSigner(s3_client=s3_client, bucket=BUCKET, clock=lambda: SIGNED_AT)

    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    app.dependency_overrides[get_file_repository] = lambda: repository
    app.dependency_overrides[get_upload_url_signer] = lambda: signer
    app.dependency_overrides[get_read_url_signer] = lambda: read_signer

    try:
        yield ContractContext(
            client=TestClient(app),
            resolver=resolver,
            repository=repository,
        )
    finally:
        app.dependency_overrides.clear()
