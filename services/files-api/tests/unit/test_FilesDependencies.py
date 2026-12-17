from __future__ import annotations

from collections.abc import Iterator

import pytest

from files_api.api import dependencies
from files_api.infrastructure.clients import UsersApiLookupClient
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    PostgresFileRepository,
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


def test_AssinadorDeEscritaExigeBucketDeQuarentena() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET_QUARENTENA"):
        dependencies.build_upload_url_signer(
            load_files_settings({"S3_BUCKET_ARQUIVOS": "sura-arquivos-local"})
        )


def test_AssinadorDeEscritaUsaOEnderecoPublicoEOBucketDeQuarentena() -> None:
    signer = dependencies.build_upload_url_signer(
        load_files_settings(
            {
                "S3_BUCKET_ARQUIVOS": "sura-arquivos-local",
                "S3_BUCKET_QUARENTENA": "sura-quarentena-local",
                "S3_PUBLIC_ENDPOINT_URL": "http://localhost:9000",
                "S3_ACCESS_KEY_ID": "chave",
                "S3_SECRET_ACCESS_KEY": "segredo",
            }
        )
    )

    assert isinstance(signer, S3UploadUrlSigner)
    # O envio do cliente nunca cai no bucket de onde as URLs de leitura sao emitidas.
    assert signer.sign_upload("file-1", "image/png", 1).url.startswith(
        "http://localhost:9000/sura-quarentena-local/file-1?"
    )


_S3_ENV = {
    "S3_BUCKET_ARQUIVOS": "sura-arquivos-local",
    "S3_BUCKET_QUARENTENA": "sura-quarentena-local",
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


def test_ArmazenamentoDasRotinasExigeOsDoisBuckets() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET_ARQUIVOS"):
        dependencies.build_released_storage(load_files_settings({}))
    with pytest.raises(ValueError, match="S3_BUCKET_QUARENTENA"):
        dependencies.build_quarantine_storage(load_files_settings({}))


def test_ArmazenamentoDasRotinasUsaOEnderecoInternoECadaBucket() -> None:
    settings = load_files_settings(_S3_ENV)
    released = dependencies.build_released_storage(settings)
    quarantine = dependencies.build_quarantine_storage(settings)

    assert isinstance(released, S3ObjectStorage)
    assert released._s3_client.meta.endpoint_url == "http://s3:9000"
    assert released._bucket == "sura-arquivos-local"
    assert quarantine._s3_client.meta.endpoint_url == "http://s3:9000"
    assert quarantine._bucket == "sura-quarentena-local"


def test_SemVarreduraConfiguradaUsaAImplementacaoQueNaoLiberaNada() -> None:
    scanner = dependencies.build_malware_scanner(load_files_settings({}))

    assert isinstance(scanner, UnconfiguredMalwareScanner)


def test_VarreduraSimuladaEEscolhidaSoPelaVariavelDeAmbiente() -> None:
    scanner = dependencies.build_malware_scanner(
        load_files_settings(
            {
                "SURA_ENV": "local",
                "FILES_SCAN_BACKEND": "simulated",
                "FILES_SCAN_SIMULATED_RESULT": "reject",
            }
        )
    )

    assert isinstance(scanner, SimulatedMalwareScanner)
    assert scanner._result is SimulatedScanResult.REJECT


def test_ConsultaDeNomesSoEnviaOTokenDeServicoComOSegredo() -> None:
    env = {"USERS_API_BASE_URL": "http://users/api/v1"}

    without = dependencies.build_user_directory(load_files_settings(env))
    secret = "segredo-de-teste-com-mais-de-32-caracteres"
    with_secret = dependencies.build_user_directory(
        load_files_settings({**env, "SERVICE_CLIENT_SECRET": secret})
    )

    assert isinstance(without, UsersApiLookupClient)
    assert without._service_tokens is None
    assert with_secret._service_tokens is not None
