"""Configuracao do notifications-api (SPEC-040, T002)."""

from __future__ import annotations

import pytest

from notifications_api.settings import (
    NotificationsSettings,
    load_notifications_settings,
)


def test_padroes_sem_variaveis() -> None:
    settings = load_notifications_settings({})

    assert settings.database_url == ""
    assert settings.sura_env == "local"
    assert settings.auth_api.base_url == "http://localhost:8000/api/v1"
    assert settings.users_api.base_url == "http://localhost:8020/api/v1"
    assert settings.users_api.timeout_seconds == 2.0
    assert settings.service_client_secret == ""
    # D4: reserva de 60 s, espera de 5 s a 5 min, laco de 30 s e corte do push em 15 min.
    assert settings.dispatch_lease_seconds == 60
    assert settings.dispatch_retry_min_seconds == 5
    assert settings.dispatch_retry_max_seconds == 300
    assert settings.dispatch_interval_seconds == 30
    assert settings.push_cutoff_seconds == 900
    # D9 e D15: aparelho por 7 dias e guarda de 30 dias.
    assert settings.device_ttl_days == 7
    assert settings.retention_days == 30
    # D8: sem credenciais por padrao, e o emissor simulado em local e test.
    assert not settings.fcm.configured
    assert not settings.apns.configured
    assert settings.uses_fake_push


def test_le_o_ambiente() -> None:
    settings = load_notifications_settings(
        {
            "DATABASE_URL": "postgresql://app:senha@db:5432/sura_notificacoes",
            "SURA_ENV": "Homologacao",
            "SERVICE_CLIENT_SECRET": "segredo",
            "AUTH_API_BASE_URL": "http://auth-api:8000/api/v1",
            "USERS_API_BASE_URL": "http://users-api:8020/api/v1",
            "USERS_API_TIMEOUT_SECONDS": "1.5",
            "USERS_API_MAX_RETRIES": "0",
            "NOTIFICATIONS_DISPATCH_LEASE_SECONDS": "90",
            "NOTIFICATIONS_DISPATCH_RETRY_MIN_SECONDS": "1",
            "NOTIFICATIONS_DISPATCH_RETRY_MAX_SECONDS": "60",
            "NOTIFICATIONS_PUSH_CUTOFF_SECONDS": "600",
            "NOTIFICATIONS_DEVICE_TTL_DAYS": "3",
            "NOTIFICATIONS_RETENTION_DAYS": "45",
            "NOTIFICATIONS_FCM_PROJECT_ID": "sura",
            "NOTIFICATIONS_FCM_CLIENT_EMAIL": "push@sura.iam",
            "NOTIFICATIONS_FCM_PRIVATE_KEY": "-----BEGIN-----\\nabc\\n-----END-----",
            "NOTIFICATIONS_APNS_TEAM_ID": "TEAM",
            "NOTIFICATIONS_APNS_KEY_ID": "KEY",
            "NOTIFICATIONS_APNS_PRIVATE_KEY": "chave",
            "NOTIFICATIONS_APNS_BUNDLE_ID": "br.com.sura",
            "NOTIFICATIONS_APNS_USE_SANDBOX": "true",
        }
    )

    assert settings.database_url == "postgresql+psycopg://app:senha@db:5432/sura_notificacoes"
    assert settings.sura_env == "homologacao"
    assert settings.users_api.timeout_seconds == 1.5
    assert settings.users_api.max_retries == 0
    assert settings.dispatch_lease_seconds == 90
    assert settings.dispatch_retry_min_seconds == 1
    assert settings.dispatch_retry_max_seconds == 60
    assert settings.push_cutoff_seconds == 600
    assert settings.device_ttl_days == 3
    assert settings.retention_days == 45
    assert settings.fcm.configured
    assert settings.fcm.private_key == "-----BEGIN-----\nabc\n-----END-----"
    assert settings.apns.configured
    assert settings.apns.use_sandbox
    assert not settings.uses_fake_push


def test_fora_de_local_e_test_exige_o_segredo_de_servico() -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET"):
        load_notifications_settings({"SURA_ENV": "producao"})


@pytest.mark.parametrize(
    "name",
    [
        "NOTIFICATIONS_DISPATCH_LEASE_SECONDS",
        "NOTIFICATIONS_PUSH_CUTOFF_SECONDS",
        "NOTIFICATIONS_DEVICE_TTL_DAYS",
        "NOTIFICATIONS_RETENTION_DAYS",
    ],
)
@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_prazos_invalidos_sao_recusados(name: str, value: str) -> None:
    with pytest.raises(ValueError, match=name):
        load_notifications_settings({name: value})


def test_espera_maxima_menor_que_a_minima_e_recusada() -> None:
    with pytest.raises(ValueError, match="RETRY_MAX"):
        load_notifications_settings(
            {
                "NOTIFICATIONS_DISPATCH_RETRY_MIN_SECONDS": "60",
                "NOTIFICATIONS_DISPATCH_RETRY_MAX_SECONDS": "5",
            }
        )


def test_segredos_nao_aparecem_no_repr() -> None:
    settings = load_notifications_settings(
        {
            "DATABASE_URL": "postgresql://app:senha-do-banco@db/x",
            "SERVICE_CLIENT_SECRET": "segredo-de-servico",
            "NOTIFICATIONS_FCM_PRIVATE_KEY": "chave-fcm",
            "NOTIFICATIONS_APNS_PRIVATE_KEY": "chave-apns",
        }
    )

    text = repr(settings)
    for secret in ("senha-do-banco", "segredo-de-servico", "chave-fcm", "chave-apns"):
        assert secret not in text
    assert isinstance(settings, NotificationsSettings)
