from __future__ import annotations

from collections.abc import Iterator

import pytest

from files_api.api import dependencies
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    PostgresFileRepository,
)
from files_api.infrastructure.storage import (
    S3ObjectStorage,
    S3ReadUrlSigner,
    S3UploadUrlSigner,
)
from files_api.settings import load_files_settings


@pytest.fixture(autouse=True)
def _limpar_caches() -> Iterator[None]:
    dependencies.get_session_factory.cache_clear()
    yield
    dependencies.get_session_factory.cache_clear()


def test_BackendMemoryUsaRepositorioEmMemoria() -> None:
    settings = load_files_settings({})

    assert isinstance(dependencies.build_file_repository(settings), InMemoryFileRepository)


def test_BackendPostgresUsaRepositorioPostgres(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_files_settings(
        {"FILES_REPOSITORY_BACKEND": "postgres", "DATABASE_URL": "sqlite+pysqlite:///:memory:"}
    )
    monkeypatch.setattr(dependencies, "get_files_settings", lambda: settings)

    assert isinstance(dependencies.build_file_repository(settings), PostgresFileRepository)


def test_AssinadorExigeBucket() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET_ARQUIVOS"):
        dependencies.build_upload_url_signer(load_files_settings({}))


def test_AssinadorUsaOEnderecoPublico() -> None:
    signer = dependencies.build_upload_url_signer(
        load_files_settings(
            {
                "S3_BUCKET_ARQUIVOS": "sura-arquivos-local",
                "S3_PUBLIC_ENDPOINT_URL": "http://localhost:9000",
                "S3_ACCESS_KEY_ID": "chave",
                "S3_SECRET_ACCESS_KEY": "segredo",
            }
        )
    )

    assert isinstance(signer, S3UploadUrlSigner)
    assert signer.sign_upload("file-1", "image/png", 1).url.startswith(
        "http://localhost:9000/sura-arquivos-local/file-1?"
    )


_S3_ENV = {
    "S3_BUCKET_ARQUIVOS": "sura-arquivos-local",
    "S3_PUBLIC_ENDPOINT_URL": "http://localhost:9000",
    "S3_ENDPOINT_URL": "http://s3:9000",
    "S3_ACCESS_KEY_ID": "chave",
    "S3_SECRET_ACCESS_KEY": "segredo",
}


def test_AssinadorDeLeituraExigeBucket() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET_ARQUIVOS"):
        dependencies.build_read_url_signer(load_files_settings({}))


def test_AssinadorDeLeituraUsaOEnderecoPublico() -> None:
    signer = dependencies.build_read_url_signer(load_files_settings(_S3_ENV))

    assert isinstance(signer, S3ReadUrlSigner)
    assert signer.sign_read("file-1").url.startswith(
        "http://localhost:9000/sura-arquivos-local/file-1?"
    )


def test_ArmazenamentoDasRotinasExigeBucket() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET_ARQUIVOS"):
        dependencies.build_object_storage(load_files_settings({}))


def test_ArmazenamentoDasRotinasUsaOEnderecoInterno() -> None:
    storage = dependencies.build_object_storage(load_files_settings(_S3_ENV))

    assert isinstance(storage, S3ObjectStorage)
    assert storage._s3_client.meta.endpoint_url == "http://s3:9000"
