"""Criterios das TASK-ARQ-001, TASK-ARQ-002 e TASK-ARQ-003 contra o armazenamento local.

Os testes so rodam com `FILES_S3_INTEGRATION=1` e o ambiente local de pe
(`docker compose up s3 s3-init`), com as variaveis `S3_*` do `infra/compose/.env`
(`S3_PUBLIC_ENDPOINT_URL`, `S3_ENDPOINT_URL`, `S3_BUCKET_ARQUIVOS`,
`S3_BUCKET_QUARENTENA`, `S3_ACCESS_KEY_ID` e `S3_SECRET_ACCESS_KEY`). Fora do Docker,
os dois enderecos sao `http://localhost:9000`. Cada teste apaga os objetos que criou.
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
    build_file_contents,
    build_quarantine_storage,
    build_read_url_signer,
    build_released_storage,
    build_upload_url_signer,
)
from files_api.application.errors import FileInQuarantineError
from files_api.application.file_contents import reprocessed_key
from files_api.application.file_link_service import FileLinkService
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.file_service import FileService
from files_api.application.orphan_cleanup import OrphanFileCleanup
from files_api.application.quarantine import QuarantineVerification
from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.content_validators import default_content_validators
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.infrastructure.scanning import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
)
from files_api.settings import FilesSettings, load_files_settings

pytestmark = pytest.mark.skipif(
    os.environ.get("FILES_S3_INTEGRATION") != "1",
    reason="Defina FILES_S3_INTEGRATION=1 com o S3 local de pe para rodar.",
)

register_heif_opener()

UPLOADER = Principal(user_id="user-integracao", permissions=(GrantedPermission(FILES_CREATE),))
READER = Principal(user_id="leitor-integracao", permissions=(GrantedPermission(FILES_READ),))


@pytest.fixture
def settings() -> FilesSettings:
    return load_files_settings()


@pytest.fixture
def s3(settings: FilesSettings) -> Iterator[tuple[object, list[str]]]:
    """Bucket de liberados e a lista de chaves a apagar no fim, nos dois buckets."""

    storage = build_released_storage(settings)
    contents = build_file_contents(settings)
    created: list[str] = []
    yield storage, created
    for key in created:
        contents.delete(key)


class _NoSecurityEvents:
    def record(self, event) -> None:
        pass


def _verification(
    settings: FilesSettings,
    repository,
    result: SimulatedScanResult,
) -> QuarantineVerification:
    return QuarantineVerification(
        repository=repository,
        contents=build_file_contents(settings),
        validators=default_content_validators(),
        scanner=SimulatedMalwareScanner(result),
        security_events=_NoSecurityEvents(),
    )


def _keys(settings: FilesSettings, bucket: str, prefix: str) -> list[str]:
    client = build_released_storage(settings)._s3_client
    listed = client.list_objects_v2(Bucket=bucket, Prefix=prefix)
    return sorted(item["Key"] for item in listed.get("Contents", []))


def _upload(
    settings: FilesSettings,
    repository,
    content: bytes,
    content_type: str,
    purpose: FilePurpose = FilePurpose.PROPERTY_PHOTO,
) -> FileRecord:
    """Cria o registro e envia o binario pela URL de escrita, como o cliente faz.

    Por padrao, foto da propriedade: sem nome obrigatorio e sujeita a rotina de orfaos
    (SPEC-001, D1). A biblioteca (`general`) exige nome.
    """

    service = FileService(
        repository=repository,
        upload_url_signer=build_upload_url_signer(settings),
    )
    view = service.create(
        UPLOADER,
        NewFile(
            content_type=FileContentType(content_type),
            size_bytes=len(content),
            purpose=purpose,
            name="integracao" if purpose is FilePurpose.GENERAL else None,
        ),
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


def _jpeg() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (64, 32), (30, 120, 200)).save(output, format="JPEG")
    return output.getvalue()


def _released_for_preview(settings: FilesSettings, s3) -> tuple[FileReadUrlService, str]:
    """Envia, verifica e libera um JPEG; devolve o servico da pre-visualizacao."""

    _, created = s3
    repository = InMemoryFileRepository()
    # Biblioteca: quem le e outra pessoa, com `files.files.read` (ADR-054, item 6).
    record = _upload(settings, repository, _jpeg(), "image/jpeg", FilePurpose.GENERAL)
    created.append(record.storage_key)
    service = FileReadUrlService(repository, build_read_url_signer(settings))

    # Em verificacao, a pre-visualizacao e recusada antes de qualquer assinatura.
    with pytest.raises(FileInQuarantineError):
        service.issue_preview(READER, record.file_id)

    assert _verification(settings, repository, SimulatedScanResult.APPROVE).verify(
        record.file_id
    ).released
    return service, record.file_id


def test_PreVisualizacaoFuncionaDentroDos15Minutos(
    settings: FilesSettings, s3, monkeypatch: pytest.MonkeyPatch
) -> None:
    service, file_id = _released_for_preview(settings, s3)
    _sign_as_if(monkeypatch, minutes_ago=14)

    response = httpx.get(service.issue_preview(READER, file_id).url)

    assert response.status_code == 200
    assert response.content[:3] == b"\xff\xd8\xff"


def test_PreVisualizacaoDeixaDeFuncionarApos15Minutos(
    settings: FilesSettings, s3, monkeypatch: pytest.MonkeyPatch
) -> None:
    service, file_id = _released_for_preview(settings, s3)
    # Emitida ha 15 minutos e 30 segundos pela propria pre-visualizacao (TASK-ARQ-003).
    _sign_as_if(monkeypatch, minutes_ago=15.5)

    url = service.issue_preview(READER, file_id).url

    assert httpx.get(url).status_code in {400, 403}


def test_EnvioDiferenteDoTamanhoDeclaradoERecusado(settings: FilesSettings, s3) -> None:
    _, created = s3
    service = FileService(
        repository=InMemoryFileRepository(),
        upload_url_signer=build_upload_url_signer(settings),
    )
    view = service.create(UPLOADER, NewFile(content_type=FileContentType.JPEG, size_bytes=10, purpose=FilePurpose.PROPERTY_PHOTO))
    created.append(view.record.storage_key)

    response = httpx.put(
        view.upload_url.url,
        content=b"x" * 11,
        headers={"Content-Type": "image/jpeg"},
    )

    assert response.status_code in {400, 403}


def test_EnvioCaiNaQuarentenaENaoNoBucketDeLeitura(settings: FilesSettings, s3) -> None:
    _, created = s3
    repository = InMemoryFileRepository()
    record = _upload(settings, repository, _heic(), "image/heic")
    created.append(record.storage_key)

    assert build_quarantine_storage(settings).read(record.storage_key) is not None
    assert _keys(settings, settings.s3_bucket, record.storage_key) == []


def test_HeicAprovadoEServidoComoJpegEOOriginalNaoPermanece(
    settings: FilesSettings, s3
) -> None:
    storage, created = s3
    repository = InMemoryFileRepository()
    record = _upload(settings, repository, _heic(), "image/heic")
    created.append(record.storage_key)

    report = _verification(settings, repository, SimulatedScanResult.APPROVE).verify(
        record.file_id
    )

    assert report.released
    assert repository.get_by_id(record.file_id).status is FileStatus.RELEASED
    # Nada sobra na quarentena: nem o HEIC enviado, nem o reprocessado.
    assert _keys(settings, settings.s3_quarantine_bucket, record.storage_key) == []
    assert _keys(settings, settings.s3_bucket, record.storage_key) == [record.storage_key]
    client = storage._s3_client
    head = client.head_object(Bucket=settings.s3_bucket, Key=record.storage_key)
    assert head["ContentType"] == "image/jpeg"
    url = FileReadUrlService(repository, build_read_url_signer(settings)).issue(record.file_id)
    served = httpx.get(url.url)
    assert served.status_code == 200
    assert served.content[:3] == b"\xff\xd8\xff"


def test_ReprovadoNaVarreduraNaoChegaAoBucketDeLeitura(settings: FilesSettings, s3) -> None:
    _, created = s3
    repository = InMemoryFileRepository()
    record = _upload(settings, repository, _heic(), "image/heic")
    created.append(record.storage_key)

    _verification(settings, repository, SimulatedScanResult.REJECT).verify(record.file_id)

    assert repository.get_by_id(record.file_id).status is FileStatus.REMOVED
    assert _keys(settings, settings.s3_quarantine_bucket, record.storage_key) == []
    assert _keys(settings, settings.s3_bucket, record.storage_key) == []


def test_ReenvioPelaMesmaUrlNaoAlteraOConteudoVerificado(settings: FilesSettings, s3) -> None:
    _, created = s3
    repository = InMemoryFileRepository()
    service = FileService(
        repository=repository,
        upload_url_signer=build_upload_url_signer(settings),
    )
    content = _heic()
    view = service.create(
        UPLOADER,
        NewFile(
            content_type=FileContentType.HEIC,
            size_bytes=len(content),
            purpose=FilePurpose.PROPERTY_PHOTO,
        ),
    )
    created.append(view.record.storage_key)
    headers = {"Content-Type": "image/heic", "Content-Length": str(len(content))}
    assert httpx.put(view.upload_url.url, content=content, headers=headers).status_code == 200

    _verification(settings, repository, SimulatedScanResult.NO_RESPONSE).verify(
        view.record.file_id
    )
    reprocessed = build_quarantine_storage(settings).read(reprocessed_key(view.record.storage_key))
    # Mesmo tamanho declarado, conteudo diferente, pela mesma URL ainda valida.
    tampered = bytes(reversed(content))
    assert httpx.put(view.upload_url.url, content=tampered, headers=headers).status_code == 200

    assert (
        build_quarantine_storage(settings).read(reprocessed_key(view.record.storage_key))
        == reprocessed
    )


def test_RotinaDeOrfaosRemoveDoBucketSoOOrfaoAntigo(settings: FilesSettings, s3) -> None:
    _, created = s3
    storage = build_quarantine_storage(settings)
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
    report = OrphanFileCleanup(
        repository, build_file_contents(settings), clock=lambda: later
    ).run()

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
