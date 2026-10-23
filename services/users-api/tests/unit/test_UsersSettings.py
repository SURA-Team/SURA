from __future__ import annotations

import pytest

from users_api.settings import UsersSettings, load_users_settings


def test_PadroesDoAmbienteLocal() -> None:
    assert load_users_settings({}) == UsersSettings(database_url="", sura_env="local")


def test_LeVariaveisDeAmbiente() -> None:
    settings = load_users_settings(
        {"DATABASE_URL": " postgresql+psycopg://u:s@postgres/sura_usuarios ", "SURA_ENV": "TEST"}
    )

    assert settings.database_url == "postgresql+psycopg://u:s@postgres/sura_usuarios"
    assert settings.sura_env == "test"


def test_RejeitaAmbienteDesconhecido() -> None:
    with pytest.raises(ValueError, match="SURA_ENV"):
        load_users_settings({"SURA_ENV": "staging"})


def test_LeAAuthApiComOsPadroesDoOrgApi() -> None:
    # Sem /api/v1 ate a TASK-AUTH-023: hoje a auth-api responde em /auth.
    assert load_users_settings({}).auth_api_base_url == "http://localhost:8000"

    settings = load_users_settings(
        {
            "AUTH_API_BASE_URL": "http://auth-api:8000/api/v1",
            "AUTH_API_TIMEOUT_SECONDS": "0.5",
            "AUTH_API_MAX_RETRIES": "0",
            "AUTH_API_CIRCUIT_FAILURE_THRESHOLD": "3",
            "AUTH_API_CIRCUIT_RESET_SECONDS": "10",
        }
    )

    assert settings.auth_api_base_url == "http://auth-api:8000/api/v1"
    assert settings.auth_api_timeout_seconds == 0.5
    assert settings.auth_api_max_retries == 0
    assert settings.auth_api_circuit_failure_threshold == 3
    assert settings.auth_api_circuit_reset_seconds == 10.0


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("AUTH_API_TIMEOUT_SECONDS", "0"),
        ("AUTH_API_MAX_RETRIES", "-1"),
        ("AUTH_API_CIRCUIT_FAILURE_THRESHOLD", "0"),
        ("AUTH_API_CIRCUIT_RESET_SECONDS", "abc"),
        ("AUTH_API_TIMEOUT_SECONDS", "nan"),
        ("AUTH_API_TIMEOUT_SECONDS", "inf"),
    ],
)
def test_RejeitaConfiguracaoDaAuthApiInvalida(name: str, value: str) -> None:
    with pytest.raises(ValueError, match=name):
        load_users_settings({name: value})


def test_UrlDoBancoNaoApareceNaRepresentacao() -> None:
    assert "segredo" not in repr(UsersSettings(database_url="postgresql://u:segredo@h/db"))


def test_ConsultaDeCepUsaOViaCepRealEORedisLocal() -> None:
    # TASK-USER-016: ViaCEP real tambem no ambiente local (decisao de 2026-10-22).
    defaults = load_users_settings({})
    assert defaults.viacep_base_url == "https://viacep.com.br/ws"
    assert defaults.redis_url == "redis://localhost:6379/0"
    assert "redis_url" not in repr(defaults)

    settings = load_users_settings(
        {
            "REDIS_URL": "redis://redis:6379/0",
            "VIACEP_BASE_URL": "https://viacep.test/ws",
            "VIACEP_TIMEOUT_SECONDS": "1.5",
            "VIACEP_MAX_RETRIES": "0",
            "VIACEP_CIRCUIT_FAILURE_THRESHOLD": "3",
            "VIACEP_CIRCUIT_RESET_SECONDS": "10",
        }
    )

    assert settings.redis_url == "redis://redis:6379/0"
    assert settings.viacep_base_url == "https://viacep.test/ws"
    assert settings.viacep_timeout_seconds == 1.5
    assert settings.viacep_max_retries == 0
    assert settings.viacep_circuit_failure_threshold == 3
    assert settings.viacep_circuit_reset_seconds == 10.0


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("VIACEP_TIMEOUT_SECONDS", "0"),
        ("VIACEP_MAX_RETRIES", "-1"),
        ("VIACEP_CIRCUIT_FAILURE_THRESHOLD", "0"),
        ("VIACEP_CIRCUIT_RESET_SECONDS", "abc"),
    ],
)
def test_RejeitaConfiguracaoDoViaCepInvalida(name: str, value: str) -> None:
    with pytest.raises(ValueError, match=name):
        load_users_settings({name: value})
