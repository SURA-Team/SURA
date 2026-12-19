from __future__ import annotations

import pytest

from files_api.settings import load_files_settings


def test_PadroesSemVariaveis() -> None:
    settings = load_files_settings({})

    assert settings.repository_backend == "memory"
    assert settings.auth_api_base_url == "http://localhost:8000/api/v1"
    assert settings.s3_region == "us-east-1"
    assert settings.s3_bucket == ""
    assert settings.upload_url_ttl_seconds == 600


def test_LeAsVariaveisS3DoAmbienteLocal() -> None:
    settings = load_files_settings(
        {
            "S3_PUBLIC_ENDPOINT_URL": "http://localhost:9000",
            "S3_REGION": "sa-east-1",
            "S3_BUCKET_ARQUIVOS": "sura-arquivos-local",
            "S3_ACCESS_KEY_ID": "sura_arquivos",
            "S3_SECRET_ACCESS_KEY": "segredo",
            "FILES_UPLOAD_URL_TTL_SECONDS": "300",
        }
    )

    assert settings.s3_public_endpoint_url == "http://localhost:9000"
    assert settings.s3_region == "sa-east-1"
    assert settings.s3_bucket == "sura-arquivos-local"
    assert settings.s3_access_key_id == "sura_arquivos"
    assert settings.upload_url_ttl_seconds == 300


def test_SegredosNaoAparecemNaRepresentacao() -> None:
    settings = load_files_settings(
        {
            "S3_SECRET_ACCESS_KEY": "segredo-s3",
            "S3_ACCESS_KEY_ID": "chave-s3",
            "DATABASE_URL": "postgresql://u:senha-db@h/db",
        }
    )

    assert "segredo-s3" not in repr(settings)
    assert "chave-s3" not in repr(settings)
    assert "senha-db" not in repr(settings)


def test_PostgresExigeDatabaseUrlENormalizaODriver() -> None:
    with pytest.raises(ValueError):
        load_files_settings({"FILES_REPOSITORY_BACKEND": "postgres"})

    settings = load_files_settings(
        {
            "FILES_REPOSITORY_BACKEND": "postgres",
            "DATABASE_URL": "postgresql://sura_arquivos:x@localhost:5432/sura_arquivos",
        }
    )

    assert settings.database_url.startswith("postgresql+psycopg://")


@pytest.mark.parametrize(
    "env",
    [
        {"FILES_REPOSITORY_BACKEND": "sqlite"},
        {"FILES_UPLOAD_URL_TTL_SECONDS": "0"},
        {"FILES_UPLOAD_URL_TTL_SECONDS": "dez"},
        {"AUTH_API_TIMEOUT_SECONDS": "-1"},
    ],
)
def test_ValoresInvalidosSaoRecusados(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        load_files_settings(env)


def test_EnderecoInternoDoArmazenamentoESeparadoDoPublico() -> None:
    settings = load_files_settings(
        {
            "S3_PUBLIC_ENDPOINT_URL": "http://localhost:9000",
            "S3_ENDPOINT_URL": "http://s3:9000",
        }
    )

    assert settings.s3_public_endpoint_url == "http://localhost:9000"
    assert settings.s3_endpoint_url == "http://s3:9000"
    assert load_files_settings({}).s3_endpoint_url == ""


@pytest.mark.parametrize("env", ["development", "homologacao", "production"])
def test_SegredoDoTokenDeServicoEObrigatorioForaDoLocal(env: str) -> None:
    # Sem o segredo, o servico nao pede o token de servico e Usuarios recusaria toda
    # chamada (ADR-031, SPEC-001).
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET"):
        load_files_settings({"SURA_ENV": env})

    settings = load_files_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-arq"})

    assert settings.service_client_secret == "segredo-arq"
    assert "segredo-arq" not in repr(settings)


@pytest.mark.parametrize("env", ["local", "test"])
def test_LocalETesteSobemSemOSegredoDoTokenDeServico(env: str) -> None:
    assert load_files_settings({"SURA_ENV": env}).service_client_secret == ""


def test_ClienteDeUsuariosTemTimeoutRetentativaECircuitBreaker() -> None:
    padrao = load_files_settings({})

    assert padrao.users_api_timeout_seconds == 2.0
    assert padrao.users_api_max_retries == 1
    assert padrao.users_api_circuit_failure_threshold == 5
    assert padrao.users_api_circuit_reset_seconds == 30.0

    ajustado = load_files_settings(
        {
            "USERS_API_BASE_URL": "http://mock-usuarios:4010/api/v1",
            "USERS_API_CIRCUIT_FAILURE_THRESHOLD": "3",
            "USERS_API_CIRCUIT_RESET_SECONDS": "10",
        }
    )

    assert ajustado.users_api_base_url == "http://mock-usuarios:4010/api/v1"
    assert ajustado.users_api_circuit_failure_threshold == 3
    assert ajustado.users_api_circuit_reset_seconds == 10.0


@pytest.mark.parametrize(
    "name", ["USERS_API_CIRCUIT_FAILURE_THRESHOLD", "USERS_API_CIRCUIT_RESET_SECONDS"]
)
def test_CircuitBreakerDeUsuariosRecusaZero(name: str) -> None:
    with pytest.raises(ValueError, match=name):
        load_files_settings({name: "0"})


# SPEC-002, T002: Estrutura Organizacional para o acesso as pastas.


def test_ClienteDeEstruturaTemTimeoutRetentativaECircuitBreaker() -> None:
    padrao = load_files_settings({})

    assert padrao.org_api_base_url == "http://localhost:8010/api/v1"
    assert padrao.org_api_timeout_seconds == 2.0
    assert padrao.org_api_max_retries == 1
    assert padrao.org_api_circuit_failure_threshold == 5
    assert padrao.org_api_circuit_reset_seconds == 30.0

    ajustado = load_files_settings(
        {
            "ORG_API_BASE_URL": "http://toxiproxy:8666",
            "ORG_API_TIMEOUT_SECONDS": "1.5",
            "ORG_API_MAX_RETRIES": "0",
        }
    )

    assert ajustado.org_api_base_url == "http://toxiproxy:8666"
    assert ajustado.org_api_timeout_seconds == 1.5
    assert ajustado.org_api_max_retries == 0


@pytest.mark.parametrize(
    "name", ["ORG_API_CIRCUIT_FAILURE_THRESHOLD", "ORG_API_CIRCUIT_RESET_SECONDS"]
)
def test_CircuitBreakerDeEstruturaRecusaZero(name: str) -> None:
    with pytest.raises(ValueError, match=name):
        load_files_settings({name: "0"})
