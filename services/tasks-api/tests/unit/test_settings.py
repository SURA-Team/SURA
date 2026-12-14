"""Configuracao do tasks-api (SPEC-035, T002)."""

from __future__ import annotations

import pytest

from tasks_api.settings import (
    DEFAULT_RECONCILIATION_INTERVAL_SECONDS,
    DEFAULT_RETENTION_YEARS,
    DEFAULT_TIME_ZONE,
    TasksSettings,
    load_tasks_settings,
)


def test_padroes_sem_variaveis() -> None:
    settings = load_tasks_settings({})

    assert settings.database_url == ""
    assert settings.purge_database_url == ""
    assert settings.sura_env == "local"
    assert settings.time_zone == DEFAULT_TIME_ZONE == "America/Sao_Paulo"
    assert settings.reconciliation_interval_seconds == DEFAULT_RECONCILIATION_INTERVAL_SECONDS
    assert DEFAULT_RECONCILIATION_INTERVAL_SECONDS == 900
    assert settings.retention_years == DEFAULT_RETENTION_YEARS == 5
    assert settings.auth_api.base_url == "http://localhost:8000/api/v1"
    assert settings.users_api.base_url == "http://localhost:8020/api/v1"
    assert settings.org_api.base_url == "http://localhost:8010/api/v1"
    assert settings.files_api.base_url == "http://localhost:8030/api/v1"
    assert settings.service_client_secret == ""


def test_le_o_ambiente() -> None:
    settings = load_tasks_settings(
        {
            "DATABASE_URL": "postgresql://app:senha@db:5432/sura_tarefas",
            "TASKS_PURGE_DATABASE_URL": "postgresql://expurgo:senha@db:5432/sura_tarefas",
            "SURA_ENV": "TEST",
            "AUTH_API_BASE_URL": "http://auth-api:8000/api/v1",
            "USERS_API_BASE_URL": "http://users-api:8020/api/v1",
            "USERS_API_TIMEOUT_SECONDS": "1.5",
            "USERS_API_MAX_RETRIES": "0",
            "ORG_API_BASE_URL": "http://org-api:8010/api/v1",
            "ORG_API_CIRCUIT_FAILURE_THRESHOLD": "3",
            "FILES_API_BASE_URL": "http://files-api:8030/api/v1",
            "FILES_API_CIRCUIT_RESET_SECONDS": "10",
            "TASKS_TIME_ZONE": "America/Manaus",
            "TASKS_RECONCILIATION_INTERVAL_SECONDS": "60",
            "TASKS_RETENTION_YEARS": "7",
        }
    )

    # O driver psycopg 3 e o do SQLAlchemy.
    assert settings.database_url == "postgresql+psycopg://app:senha@db:5432/sura_tarefas"
    assert settings.purge_database_url == (
        "postgresql+psycopg://expurgo:senha@db:5432/sura_tarefas"
    )
    assert settings.sura_env == "test"
    assert settings.auth_api.base_url == "http://auth-api:8000/api/v1"
    assert settings.users_api.base_url == "http://users-api:8020/api/v1"
    assert settings.users_api.timeout_seconds == 1.5
    assert settings.users_api.max_retries == 0
    assert settings.org_api.circuit_failure_threshold == 3
    assert settings.files_api.circuit_reset_seconds == 10.0
    assert settings.time_zone == "America/Manaus"
    assert settings.reconciliation_interval_seconds == 60
    assert settings.retention_years == 7


@pytest.mark.parametrize("time_zone", ["Brasil/Curitiba", "America/Nao_Existe", "../etc"])
def test_recusa_fuso_invalido(time_zone: str) -> None:
    with pytest.raises(ValueError, match="TASKS_TIME_ZONE"):
        load_tasks_settings({"TASKS_TIME_ZONE": time_zone})


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("TASKS_RECONCILIATION_INTERVAL_SECONDS", "0"),
        ("TASKS_RECONCILIATION_INTERVAL_SECONDS", "quinze"),
        ("TASKS_RETENTION_YEARS", "0"),
        ("TASKS_RETENTION_YEARS", "-1"),
        ("USERS_API_TIMEOUT_SECONDS", "0"),
    ],
)
def test_recusa_numero_invalido(name: str, value: str) -> None:
    with pytest.raises(ValueError, match=name):
        load_tasks_settings({name: value})


def test_fora_de_local_e_test_exige_o_segredo_do_token_de_servico() -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET"):
        load_tasks_settings({"SURA_ENV": "development"})

    settings = load_tasks_settings(
        {"SURA_ENV": "development", "SERVICE_CLIENT_SECRET": "segredo-do-tasks-api"}
    )
    assert settings.service_client_secret == "segredo-do-tasks-api"


def test_repr_nao_mostra_urls_de_banco_nem_segredo() -> None:
    settings = TasksSettings(
        database_url="postgresql+psycopg://app:senha-app@db/sura_tarefas",
        purge_database_url="postgresql+psycopg://expurgo:senha-expurgo@db/sura_tarefas",
        service_client_secret="segredo-do-tasks-api",
    )

    text = repr(settings)
    assert "senha-app" not in text
    assert "senha-expurgo" not in text
    assert "segredo-do-tasks-api" not in text
