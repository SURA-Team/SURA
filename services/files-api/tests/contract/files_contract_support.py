from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from access_fakes import FakeOrganization, FakeUsers, ImmediateExecutor
from fastapi.testclient import TestClient

from files_api.api.dependencies import (
    get_access_audit_log,
    get_access_context_service,
    get_file_repository,
    get_folder_repository,
    get_immediate_verification,
    get_organization_directory,
    get_permission_resolver,
    get_quarantine_storage,
    get_read_url_signer,
    get_upload_event_log,
    get_upload_policy,
    get_upload_url_signer,
    get_user_access_directory,
    get_user_directory,
)
from files_api.application.access_context_service import AccessContextService
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from files_api.domain.file import FileRecord
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    FILES_FOLDERS_READ_ALL,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.domain.upload_policy import UploadPolicy
from files_api.infrastructure.audit import InMemoryAccessAuditLog
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    InMemoryFolderRepository,
)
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
# Anexo do Chat: so `files.chatAttachments.create` (ADR-054, item 4).
CHAT_TOKEN = "token-anexo-chat"
# Outra pessoa com as mesmas permissoes de quem enviou.
OTHER_UPLOADER_TOKEN = "token-outra-pessoa"
# SPEC-002: quem acessa as pastas depende dos diretorios falsos de cada teste.
MANAGER_TOKEN = "token-responsavel"
MEMBER_TOKEN = "token-colaborador"
ADMIN_TOKEN = "token-admin"
DIRECTOR_TOKEN = "token-diretoria"
MANAGER_ID = "user-manager"
MEMBER_ID = "user-member"
ADMIN_ID = "user-admin"
DIRECTOR_ID = "user-director"

UPLOADER_ID = "user-10"
CHAT_UPLOADER_ID = "chat-user-1"
OTHER_UPLOADER_ID = "user-11"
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
        if access_token == CHAT_TOKEN:
            return _principal(CHAT_UPLOADER_ID, FILES_CHAT_ATTACHMENTS_CREATE)
        if access_token == OTHER_UPLOADER_TOKEN:
            return _principal(OTHER_UPLOADER_ID, FILES_CREATE, FILES_READ)
        if access_token == MANAGER_TOKEN:
            return _principal(MANAGER_ID, FILES_CREATE, FILES_READ)
        if access_token == MEMBER_TOKEN:
            return _principal(MEMBER_ID, FILES_CREATE, FILES_READ)
        if access_token == ADMIN_TOKEN:
            return _principal(ADMIN_ID, FILES_CREATE, FILES_READ)
        if access_token == DIRECTOR_TOKEN:
            return _principal(DIRECTOR_ID, FILES_READ, FILES_FOLDERS_READ_ALL)

        raise AccessTokenRejectedError


@dataclass
class ContractQuarantine:
    """Bucket de quarentena em memoria: so a existencia do objeto importa aqui."""

    keys: set[str] = field(default_factory=set)

    def read(self, storage_key: str) -> bytes | None:
        return b"conteudo" if storage_key in self.keys else None

    def exists(self, storage_key: str) -> bool:
        return storage_key in self.keys

    def write(self, storage_key: str, content: bytes, content_type: str) -> None:
        self.keys.add(storage_key)

    def delete(self, storage_key: str) -> None:
        self.keys.discard(storage_key)


@dataclass
class ContractUploadEvents:
    completed: list[tuple[str, str]] = field(default_factory=list)
    failures: list[tuple[str, str]] = field(default_factory=list)

    def upload_completed(self, record: FileRecord, correlation_id: str) -> None:
        self.completed.append((record.file_id, correlation_id))

    def verification_failed(self, file_id: str, error_type: str, correlation_id: str) -> None:
        self.failures.append((file_id, error_type))

    def verification_finished(self, report, correlation_id: str) -> None:
        pass

    def verification_skipped(self, file_id: str, reason: str, correlation_id: str) -> None:
        pass


@dataclass
class ContractVerification:
    """Registra a verificacao iniciada depois da resposta de `completeFileUpload`."""

    started: list[tuple[str, str]] = field(default_factory=list)
    reserved: set[str] = field(default_factory=set)

    def reserve(self, file_id: str) -> bool:
        # A verificacao simulada nao termina: a reserva fica, como se ainda rodasse.
        if file_id in self.reserved:
            return False
        self.reserved.add(file_id)
        return True

    def run(self, file_id: str, correlation_id: str) -> None:
        self.started.append((file_id, correlation_id))


@dataclass
class ContractUsers:
    """Servico de Usuarios: `names` vazio e o caso sem resposta, ou sem nome."""

    names: dict[str, str] = field(default_factory=dict)
    calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)

    def names_by_id(self, user_ids: Sequence[str], correlation_id: str | None) -> dict[str, str]:
        self.calls.append((tuple(user_ids), correlation_id))
        return {user_id: self.names[user_id] for user_id in user_ids if user_id in self.names}


@dataclass
class ContractPolicy:
    """Politica do ambiente; `scan_configured` muda com o teste (ADR-053, item 2)."""

    scan_configured: bool = False

    def current(self) -> UploadPolicy:
        return UploadPolicy(scan_configured=self.scan_configured)


@dataclass
class ContractContext:
    client: TestClient
    resolver: ContractPermissionResolver
    repository: InMemoryFileRepository
    quarantine: ContractQuarantine = field(default_factory=ContractQuarantine)
    events: ContractUploadEvents = field(default_factory=ContractUploadEvents)
    verification: ContractVerification = field(default_factory=ContractVerification)
    policy: ContractPolicy = field(default_factory=ContractPolicy)
    folders: InMemoryFolderRepository | None = None
    users: ContractUsers = field(default_factory=ContractUsers)
    user_access: FakeUsers = field(default_factory=FakeUsers)
    organization: FakeOrganization = field(default_factory=FakeOrganization)
    audit: InMemoryAccessAuditLog = field(default_factory=InMemoryAccessAuditLog)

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

    def get_file(
        self,
        file_id: str,
        token: str | None = READER_TOKEN,
        headers: dict[str, str] | None = None,
    ) -> Any:
        return self.client.get(
            f"/api/v1/files/{file_id}",
            headers={**(self.headers(token) if token else {}), **(headers or {})},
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
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self.client.request(
            method,
            f"/api/v1/files/{file_id}/links/{resource_type}/{resource_id}",
            params=params,
            headers=self.headers(token) if token else {},
        )

    def unlink(self, file_id: str, **kwargs: Any) -> Any:
        return self.link(file_id, method="DELETE", **kwargs)

    def summary(self, file_id: str, token: str | None = READER_TOKEN) -> Any:
        return self.client.get(
            f"/api/v1/files/{file_id}/summary",
            headers=self.headers(token) if token else {},
        )

    def upload_policy(self, token: str | None = READER_TOKEN, **params: Any) -> Any:
        return self.client.get(
            "/api/v1/files/upload-policy",
            params=params,
            headers=self.headers(token) if token else {},
        )

    def complete(
        self,
        file_id: str,
        token: str | None = UPLOADER_TOKEN,
        headers: dict[str, str] | None = None,
    ) -> Any:
        return self.client.post(
            f"/api/v1/files/{file_id}/upload-completion",
            headers={**(self.headers(token) if token else {}), **(headers or {})},
        )

    def renew(self, file_id: str, token: str | None = UPLOADER_TOKEN) -> Any:
        return self.client.post(
            f"/api/v1/files/{file_id}/upload-url",
            headers=self.headers(token) if token else {},
        )

    def uploaders(self, token: str | None = READER_TOKEN, **params: Any) -> Any:
        return self.client.get(
            "/api/v1/files/uploaders",
            params=params,
            headers=self.headers(token) if token else {},
        )

    def read_urls(self, body: Any, token: str | None = READER_TOKEN) -> Any:
        return self.client.post(
            "/api/v1/files/read-urls",
            json=body,
            headers=self.headers(token) if token else {},
        )

    def created_and_sent(self, token: str = UPLOADER_TOKEN, **overrides: Any) -> str:
        """Registro criado e conteudo ja no bucket de quarentena, como pelo cliente."""

        file_id = self.create(token=token, **overrides).json()["data"]["fileId"]
        self.quarantine.keys.add(self.repository.get_by_id(file_id).storage_key)
        return file_id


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
    # Arquivos e pastas dividem o estado, como no modo em memoria do servico.
    folders = InMemoryFolderRepository()
    repository = folders.files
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

    context = ContractContext(
        client=TestClient(app),
        resolver=resolver,
        repository=repository,
        folders=folders,
    )
    contexts = AccessContextService(
        context.user_access, context.organization, executor=ImmediateExecutor()
    )

    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    app.dependency_overrides[get_file_repository] = lambda: repository
    app.dependency_overrides[get_upload_url_signer] = lambda: signer
    app.dependency_overrides[get_read_url_signer] = lambda: read_signer
    app.dependency_overrides[get_user_directory] = lambda: context.users
    app.dependency_overrides[get_upload_policy] = context.policy.current
    app.dependency_overrides[get_quarantine_storage] = lambda: context.quarantine
    app.dependency_overrides[get_upload_event_log] = lambda: context.events
    app.dependency_overrides[get_immediate_verification] = lambda: context.verification
    app.dependency_overrides[get_folder_repository] = lambda: folders
    app.dependency_overrides[get_user_access_directory] = lambda: context.user_access
    app.dependency_overrides[get_organization_directory] = lambda: context.organization
    app.dependency_overrides[get_access_audit_log] = lambda: context.audit
    app.dependency_overrides[get_access_context_service] = lambda: contexts

    try:
        yield context
    finally:
        app.dependency_overrides.clear()
