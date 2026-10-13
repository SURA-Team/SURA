"""Criterios da TASK-ARQ-001 contra o armazenamento local da TASK-INFRA-003.

Os testes so rodam com `FILES_S3_INTEGRATION=1` e o ambiente local de pe
(`docker compose up s3 s3-init`), com as variaveis `S3_*` do `infra/compose/.env`
(`S3_PUBLIC_ENDPOINT_URL`, `S3_ENDPOINT_URL`, `S3_BUCKET_ARQUIVOS`, `S3_ACCESS_KEY_ID`
e `S3_SECRET_ACCESS_KEY`). Fora do Docker, os dois enderecos sao
`http://localhost:9000`. Cada teste apaga os objetos que criou.
"""

from __future__ import annotations

import io
import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import botocore.auth
import httpx
import pytest
from PIL import Image
from pillow_heif import register_heif_opener

from files_api.api.dependencies import (
    build_object_storage,
    build_read_url_signer,
    build_upload_url_signer,
)
from files_api.application.file_link_service import FileLinkService
from files_api.application.file_service import FileService
from files_api.application.heic_conversion import HeicConversion
from files_api.application.orphan_cleanup import OrphanFileCleanup
from files_api.domain.file import FileContentType, FileRecord, NewFile
from files_api.domain.permissions import FILES_CREATE, GrantedPermission, Principal
from files_api.infrastructure.images import PillowJpegConverter
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.settings import FilesSettings, load_files_settings

pytestmark = pytest.mark.skipif(
    os.environ.get("FILES_S3_INTEGRATION") != "1",
    reason="Defina FILES_S3_INTEGRATION=1 com o S3 local de pe para rodar.",
)

register_heif_opener()

UPLOADER = Principal(user_id="user-integracao", permissions=(GrantedPermission(FILES_CREATE),))


@pytest.fixture
def settings() -> FilesSettings:
    return load_files_settings()


@pytest.fixture
def s3(settings: FilesSettings) -> Iterator[tuple[object, list[str]]]:
    """Cliente interno do armazenamento e a lista de chaves a apagar no fim."""

    storage = build_object_storage(settings)
    created: list[str] = []
    yield storage, created
    for key in created:
        storage.delete(key)


def _upload(settings: FilesSettings, repository, content: bytes, content_type: str) -> FileRecord:
    """Cria o registro e envia o binario pela URL de escrita, como o cliente faz."""

    service = FileService(
        repository=repository,
        upload_url_signer=build_upload_url_signer(settings),
    )
    view = service.create(
        UPLOADER,
        NewFile(content_type=FileContentType(content_type), size_bytes=len(content)),
    )

    response = httpx.put(
        view.upload_url.url,
        content=content,
        headers={"Content-Type": content_type, "Content-Length": str(len(content))},
    )
    assert response.status_code == 200, response.text
    return view.record


def _heic() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (64, 32), (200, 30, 30)).save(output, format="HEIF")
    return output.getvalue()


def test_BucketNaoPermiteAcessoPublico(settings: FilesSettings, s3) -> None:
    storage, created = s3
    storage.write("arq001-publico", b"conteudo", "image/jpeg")
    created.append("arq001-publico")
    base = f"{settings.s3_public_endpoint_url}/{settings.s3_bucket}"

    # Leitura e listagem sem assinatura sao recusadas.
    assert httpx.get(f"{base}/arq001-publico").status_code in {401, 403}
    assert httpx.get(f"{base}/").status_code in {401, 403}
    assert httpx.put(f"{base}/arq001-anonimo", content=b"x").status_code in {401, 403}


def test_UrlDeLeituraFuncionaDentroDos15Minutos(
    settings: FilesSettings, s3, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage, created = s3
    storage.write("arq001-leitura", b"conteudo", "image/jpeg")
    created.append("arq001-leitura")
    _sign_as_if(monkeypatch, minutes_ago=14)

    url = build_read_url_signer(settings).sign_read("arq001-leitura").url

    response = httpx.get(url)
    assert response.status_code == 200
    assert response.content == b"conteudo"


def test_UrlDeLeituraDeixaDeFuncionarApos15Minutos(
    settings: FilesSettings, s3, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage, created = s3
    storage.write("arq001-expirada", b"conteudo", "image/jpeg")
    created.append("arq001-expirada")
    # Assinada ha 15 minutos e 30 segundos com o assinador do servico (900 segundos).
    _sign_as_if(monkeypatch, minutes_ago=15.5)

    url = build_read_url_signer(settings).sign_read("arq001-expirada").url

    assert httpx.get(url).status_code in {400, 403}


def test_EnvioDiferenteDoTamanhoDeclaradoERecusado(settings: FilesSettings, s3) -> None:
    _, created = s3
    service = FileService(
        repository=InMemoryFileRepository(),
        upload_url_signer=build_upload_url_signer(settings),
    )
    view = service.create(UPLOADER, NewFile(content_type=FileContentType.JPEG, size_bytes=10))
    created.append(view.record.storage_key)

    response = httpx.put(
        view.upload_url.url,
        content=b"x" * 11,
        headers={"Content-Type": "image/jpeg"},
    )

    assert response.status_code in {400, 403}


def test_HeicEnviadoEArmazenadoComoJpegEOOriginalNaoPermanece(settings: FilesSettings, s3) -> None:
    storage, created = s3
    repository = InMemoryFileRepository()
    record = _upload(settings, repository, _heic(), "image/heic")
    created.append(record.storage_key)

    HeicConversion(repository, storage, PillowJpegConverter()).convert(record.file_id)

    client = storage._s3_client
    listed = client.list_objects_v2(Bucket=settings.s3_bucket, Prefix=record.storage_key)
    assert [item["Key"] for item in listed.get("Contents", [])] == [record.storage_key]
    head = client.head_object(Bucket=settings.s3_bucket, Key=record.storage_key)
    assert head["ContentType"] == "image/jpeg"
    content = storage.read(record.storage_key)
    assert content[:3] == b"\xff\xd8\xff"
    assert repository.get_by_id(record.file_id).content_type is FileContentType.JPEG


def test_RotinaDeOrfaosRemoveDoBucketSoOOrfaoAntigo(settings: FilesSettings, s3) -> None:
    storage, created = s3
    repository = InMemoryFileRepository()
    orphan = _upload(settings, repository, b"orfao", "image/jpeg")
    linked = _upload(settings, repository, b"vinculado", "image/jpeg")
    recent = _upload(settings, repository, b"recente", "image/jpeg")
    created.extend([orphan.storage_key, linked.storage_key, recent.storage_key])
    FileLinkService(repository).link(linked.file_id, "property", "prop-integracao")

    # Daqui a 25 horas: o orfao passou da janela, e o recente teve um vinculo removido
    # 2 horas antes, o que recomeca a janela dele.
    later = datetime.now(UTC) + timedelta(hours=25)
    repository.save(repository.get_by_id(recent.file_id).unlinked(later - timedelta(hours=2)))
    report = OrphanFileCleanup(repository, storage, clock=lambda: later).run()

    assert report.removed == (orphan.file_id,)
    assert storage.read(orphan.storage_key) is None
    assert storage.read(linked.storage_key) == b"vinculado"
    assert storage.read(recent.storage_key) == b"recente"


def _sign_as_if(monkeypatch: pytest.MonkeyPatch, minutes_ago: float) -> None:
    """Faz o boto3 assinar como se fosse `minutes_ago` minutos atras."""

    signed_at = datetime.now(UTC) - timedelta(minutes=minutes_ago)
    monkeypatch.setattr(
        botocore.auth,
        "get_current_datetime",
        lambda *args, **kwargs: signed_at.replace(tzinfo=None),
    )
