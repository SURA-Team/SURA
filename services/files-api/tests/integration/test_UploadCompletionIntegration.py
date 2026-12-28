"""Envio em tres chamadas contra o armazenamento local (SPEC-001; T030 e T046).

`createFile` -> `PUT` na URL assinada -> `completeFileUpload`, pela API HTTP, com o
bucket de quarentena e o de liberados do S3 local. A rotina `files-quarantine` nao roda
aqui: quem libera o arquivo e a verificacao iniciada pela confirmacao (pesquisa da
SPEC-001, R1), com a varredura simulada `approve`.

Roda so com `FILES_S3_INTEGRATION=1` e o S3 local de pe, como
`test_S3StorageIntegration.py`.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass

import httpx
import pytest
from document_samples import pdf
from fastapi.testclient import TestClient
from image_samples import jpeg

from files_api.api.dependencies import (
    build_file_contents,
    build_quarantine_storage,
    get_file_repository,
    get_immediate_verification,
    get_permission_resolver,
    get_upload_policy,
)
from files_api.application.quarantine import QuarantineVerification
from files_api.application.upload_completion import ImmediateVerification
from files_api.domain.file import FileStatus
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.domain.upload_policy import UploadPolicy
from files_api.infrastructure.content_validators import default_content_validators
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.infrastructure.scanning import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
)
from files_api.infrastructure.upload_event_log import StructuredUploadEventLog
from files_api.main import app
from files_api.settings import FilesSettings, load_files_settings

pytestmark = pytest.mark.skipif(
    os.environ.get("FILES_S3_INTEGRATION") != "1",
    reason="Defina FILES_S3_INTEGRATION=1 com o S3 local de pe para rodar.",
)

TOKEN = "token-integracao"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


class _Resolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        return Principal(
            user_id="user-integracao",
            permissions=(GrantedPermission(FILES_CREATE), GrantedPermission(FILES_READ)),
        )


class _NoSecurityEvents:
    def record(self, event) -> None:
        pass


@dataclass
class Env:
    client: TestClient
    settings: FilesSettings
    repository: InMemoryFileRepository
    created: list[str]


@pytest.fixture
def env() -> Iterator[Env]:
    settings = load_files_settings()
    repository = InMemoryFileRepository()
    verification = QuarantineVerification(
        repository=repository,
        contents=build_file_contents(settings),
        validators=default_content_validators(),
        scanner=SimulatedMalwareScanner(SimulatedScanResult.APPROVE),
        security_events=_NoSecurityEvents(),
    )
    app.dependency_overrides[get_permission_resolver] = _Resolver
    app.dependency_overrides[get_file_repository] = lambda: repository
    app.dependency_overrides[get_upload_policy] = lambda: UploadPolicy(scan_configured=True)
    app.dependency_overrides[get_immediate_verification] = lambda: ImmediateVerification(
        verification, StructuredUploadEventLog(env=settings.sura_env)
    )
    created: list[str] = []
    try:
        yield Env(TestClient(app), settings, repository, created)
    finally:
        app.dependency_overrides.clear()
        contents = build_file_contents(settings)
        for key in created:
            contents.delete(key)


def _create(env: Env, content: bytes, content_type: str, name: str) -> dict:
    response = env.client.post(
        "/api/v1/files",
        json={"contentType": content_type, "sizeBytes": len(content), "name": name},
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    env.created.append(env.repository.get_by_id(data["fileId"]).storage_key)
    return data


def _put(upload: dict, content: bytes, content_type: str) -> None:
    response = httpx.put(
        upload["uploadUrl"],
        content=content,
        headers={"Content-Type": content_type, "Content-Length": str(len(content))},
    )
    assert response.status_code == 200, response.text


def _complete(env: Env, file_id: str):
    return env.client.post(f"/api/v1/files/{file_id}/upload-completion", headers=HEADERS)


@pytest.mark.parametrize(
    ("content", "content_type", "name"),
    [(jpeg(), "image/jpeg", "fachada.jpg"), (pdf(), "application/pdf", "relatorio.pdf")],
    ids=["imagem", "pdf"],
)
def test_EnvioEmTresChamadasLiberaSemARotinaDeQuarentena(
    env: Env, content: bytes, content_type: str, name: str
) -> None:
    upload = _create(env, content, content_type, name)
    _put(upload, content, content_type)

    response = _complete(env, upload["fileId"])

    assert response.status_code == 202
    assert response.json()["data"]["id"] == upload["fileId"]
    # O TestClient roda a tarefa em segundo plano antes de devolver: a verificacao
    # imediata ja terminou aqui (US2-c1).
    record = env.repository.get_by_id(upload["fileId"])
    assert record.status is FileStatus.RELEASED
    assert env.client.get(
        f"/api/v1/files/{upload['fileId']}", headers=HEADERS
    ).json()["data"]["status"] == "released"


def test_ConfirmarAntesDoPutRetorna409(env: Env) -> None:
    upload = _create(env, jpeg(), "image/jpeg", "fachada.jpg")

    response = _complete(env, upload["fileId"])

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "FILE_CONTENT_NOT_RECEIVED"
    assert build_quarantine_storage(env.settings).exists(upload["fileId"]) is False


def test_PutComOutroTipoQueODeclaradoERecusadoPeloArmazenamento(env: Env) -> None:
    # A URL fixa o `Content-Type` declarado (ADR-015).
    upload = _create(env, jpeg(), "image/jpeg", "fachada.jpg")

    response = httpx.put(
        upload["uploadUrl"],
        content=jpeg(),
        headers={"Content-Type": "application/pdf", "Content-Length": str(len(jpeg()))},
    )

    assert response.status_code in {400, 403}
