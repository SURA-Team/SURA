from __future__ import annotations

import pytest

from auth_api.settings import AuthSettings, load_auth_settings

# Token de servico (SPEC-004, ADR-031): fora de `local`, `test` e `development`, a chave e
# os hashes dos segredos vem so do AWS Secrets Manager.
_SERVICE_TOKEN_SECRETS_ENV = {
    "SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID": "sura/auth-api/service-token-private-key",
    "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID": "sura/auth-api/service-client-secret-hashes",
}


@pytest.mark.parametrize(
    ("Sessao", "Refresh"),
    [("postgres", "memory"), ("memory", "postgres")],
)
def test_LoadAuthSettingsRejeitaBackendsDeSessaoERefreshDivergentes(Sessao: str, Refresh: str) -> None:
    with pytest.raises(ValueError, match="devem ser iguais"):
        load_auth_settings(
            {
                "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
                "SESSION_REPOSITORY_BACKEND": Sessao,
                "REFRESH_TOKEN_REPOSITORY_BACKEND": Refresh,
            }
        )


def test_LoadAuthSettingsAceitaBackendsIguaisDeSessaoERefresh() -> None:
    settings = load_auth_settings(
        {
            "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
            "SESSION_REPOSITORY_BACKEND": "postgres",
            "REFRESH_TOKEN_REPOSITORY_BACKEND": "postgres",
        }
    )

    assert settings.session_repository_backend == settings.refresh_token_repository_backend == "postgres"


def test_LoadAuthSettingsUsaValoresPadraoDaPoliticaAtual() -> None:
    settings = load_auth_settings({})

    assert settings == AuthSettings(
        access_token_ttl_seconds=900,
        refresh_token_ttl_seconds=604800,
        session_inactivity_timeout_seconds=1800,
        session_absolute_timeout_seconds=43200,
        password_reset_code_ttl_seconds=600,
        password_reset_token_ttl_seconds=600,
        jwt_private_key_secret_id="",
        jwt_private_key_file="",
        jwt_additional_public_key_files=(),
        jwt_issuer="sura-auth-api",
        jwt_audience="sura",
        service_token_private_key_secret_id="",
        service_token_private_key_file="",
        service_token_additional_public_key_files=(),
        service_client_secret_hashes_secret_id="",
        service_client_secret_hashes_file="",
        refresh_secret="dev-only-refresh-secret",
        database_url="",
        user_repository_backend="memory",
        session_repository_backend="memory",
        refresh_token_repository_backend="memory",
        audit_repository_backend="stdout",
        password_reset_token_repository_backend="memory",
        refresh_rotation_enabled=True,
        rate_limit_backend="redis",
        redis_url="redis://localhost:6379/0",
        auth_dev_user_enabled=False,
        auth_dev_user_id="user-1",
        auth_dev_user_password="",
        auth_dev_user_roles=(),
        login_rate_limit_max_requests=5,
        login_rate_limit_window_seconds=60,
        refresh_rate_limit_max_requests=10,
        refresh_rate_limit_window_seconds=60,
        refresh_ip_rate_limit_max_requests=30,
        refresh_ip_rate_limit_window_seconds=60,
        cors_allowed_origins=("http://localhost:5173",),
        password_forgot_rate_limit_max_requests=5,
        password_forgot_rate_limit_window_seconds=900,
        password_verify_code_rate_limit_max_requests=10,
        password_verify_code_rate_limit_window_seconds=900,
        password_reset_rate_limit_max_requests=5,
        password_reset_rate_limit_window_seconds=300,
        password_change_rate_limit_max_requests=5,
        password_change_rate_limit_window_seconds=300,
        sura_env="local",
    )
    assert settings.password_reset_pepper == "dev-only-password-reset-pepper"


def test_LoadAuthSettingsLeVariaveisDeAmbiente() -> None:
    settings = load_auth_settings(
        {
            "ACCESS_TOKEN_TTL_SECONDS": "901",
            "REFRESH_TOKEN_TTL_SECONDS": "86401",
            "SESSION_INACTIVITY_TIMEOUT_SECONDS": "1801",
            "SESSION_ABSOLUTE_TIMEOUT_SECONDS": "43201",
            "PASSWORD_RESET_CODE_TTL_SECONDS": "601",
            "PASSWORD_RESET_TOKEN_TTL_SECONDS": "1801",
            "PASSWORD_RESET_PEPPER": "pepper-de-teste",
            "JWT_PRIVATE_KEY_FILE": "segredos/auth-jwt-private-key.pem",
            "JWT_ADDITIONAL_PUBLIC_KEY_FILES": "segredos/anterior-1.pem, segredos/anterior-2.pem",
            "JWT_ISSUER": "emissor-teste",
            "JWT_AUDIENCE": "publico-teste",
            "REFRESH_SECRET": "refresh-secret-test",
            "DATABASE_URL": "postgresql://sura:sura@postgres:5432/sura",
            "USER_REPOSITORY_BACKEND": "postgres",
            "SESSION_REPOSITORY_BACKEND": "postgres",
            "REFRESH_TOKEN_REPOSITORY_BACKEND": "postgres",
            "AUDIT_REPOSITORY_BACKEND": "memory",
            "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres",
            "REFRESH_ROTATION_ENABLED": "false",
            "RATE_LIMIT_BACKEND": "memory",
            "REDIS_URL": "redis://redis:6379/1",
            "AUTH_DEV_USER_ENABLED": "true",
            "AUTH_DEV_USER_ID": "dev-admin",
            "AUTH_DEV_USER_PASSWORD": "Admin@123456",
            "AUTH_DEV_USER_ROLES": "admin, operador",
            "LOGIN_RATE_LIMIT_MAX_REQUESTS": "6",
            "LOGIN_RATE_LIMIT_WINDOW_SECONDS": "61",
            "REFRESH_RATE_LIMIT_MAX_REQUESTS": "11",
            "REFRESH_RATE_LIMIT_WINDOW_SECONDS": "62",
            "REFRESH_IP_RATE_LIMIT_MAX_REQUESTS": "31",
            "REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS": "64",
            "CORS_ALLOWED_ORIGINS": "http://localhost:5173, http://127.0.0.1:5173",
            "PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS": "7",
            "PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS": "301",
            "PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS": "12",
            "PASSWORD_VERIFY_CODE_RATE_LIMIT_WINDOW_SECONDS": "304",
            "PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS": "8",
            "PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS": "302",
            "PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS": "9",
            "PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS": "303",
        }
    )

    assert settings.access_token_ttl_seconds == 901
    assert settings.refresh_token_ttl_seconds == 86401
    assert settings.session_inactivity_timeout_seconds == 1801
    assert settings.session_absolute_timeout_seconds == 43201
    assert settings.password_reset_code_ttl_seconds == 601
    assert settings.password_reset_token_ttl_seconds == 1801
    assert settings.password_reset_pepper == "pepper-de-teste"
    assert settings.jwt_private_key_file == "segredos/auth-jwt-private-key.pem"
    assert settings.jwt_additional_public_key_files == (
        "segredos/anterior-1.pem",
        "segredos/anterior-2.pem",
    )
    assert settings.jwt_issuer == "emissor-teste"
    assert settings.jwt_audience == "publico-teste"
    assert settings.refresh_secret == "refresh-secret-test"
    assert settings.database_url == "postgresql+psycopg://sura:sura@postgres:5432/sura"
    assert settings.user_repository_backend == "postgres"
    assert settings.session_repository_backend == "postgres"
    assert settings.refresh_token_repository_backend == "postgres"
    assert settings.audit_repository_backend == "memory"
    assert settings.password_reset_token_repository_backend == "postgres"
    assert settings.refresh_rotation_enabled is False
    assert settings.rate_limit_backend == "memory"
    assert settings.redis_url == "redis://redis:6379/1"
    assert settings.auth_dev_user_enabled is True
    assert settings.auth_dev_user_id == "dev-admin"
    assert settings.auth_dev_user_password == "Admin@123456"
    assert settings.auth_dev_user_roles == ("admin", "operador")
    assert settings.login_rate_limit_max_requests == 6
    assert settings.login_rate_limit_window_seconds == 61
    assert settings.refresh_rate_limit_max_requests == 11
    assert settings.refresh_rate_limit_window_seconds == 62
    assert settings.refresh_ip_rate_limit_max_requests == 31
    assert settings.refresh_ip_rate_limit_window_seconds == 64
    assert settings.cors_allowed_origins == (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )
    assert settings.password_forgot_rate_limit_max_requests == 7
    assert settings.password_forgot_rate_limit_window_seconds == 301
    assert settings.password_verify_code_rate_limit_max_requests == 12
    assert settings.password_verify_code_rate_limit_window_seconds == 304
    assert settings.password_reset_rate_limit_max_requests == 8
    assert settings.password_reset_rate_limit_window_seconds == 302
    assert settings.password_change_rate_limit_max_requests == 9
    assert settings.password_change_rate_limit_window_seconds == 303


@pytest.mark.parametrize(
    ("EnvName", "EnvValue"),
    [
        ("ACCESS_TOKEN_TTL_SECONDS", "0"),
        ("REFRESH_TOKEN_TTL_SECONDS", "-1"),
        ("SESSION_INACTIVITY_TIMEOUT_SECONDS", "abc"),
        ("SESSION_ABSOLUTE_TIMEOUT_SECONDS", "0"),
        ("PASSWORD_RESET_TOKEN_TTL_SECONDS", "0"),
        ("PASSWORD_RESET_CODE_TTL_SECONDS", "-1"),
        ("PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS", "0"),
        ("LOGIN_RATE_LIMIT_MAX_REQUESTS", "0"),
        ("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "-1"),
        ("REFRESH_RATE_LIMIT_MAX_REQUESTS", "abc"),
        ("REFRESH_RATE_LIMIT_WINDOW_SECONDS", ""),
        ("REFRESH_IP_RATE_LIMIT_MAX_REQUESTS", "0"),
        ("REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS", "-1"),
        ("PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS", "0"),
        ("PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS", "abc"),
        ("PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS", "0"),
        ("PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS", "-1"),
        ("PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS", "0"),
        ("PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS", "abc"),
    ],
)
def test_LoadAuthSettingsRejeitaTtlsInvalidosQuandoInformados(EnvName: str, EnvValue: str) -> None:
    env = {
        "ACCESS_TOKEN_TTL_SECONDS": "900",
        "REFRESH_TOKEN_TTL_SECONDS": "86400",
        "SESSION_INACTIVITY_TIMEOUT_SECONDS": "1800",
        "SESSION_ABSOLUTE_TIMEOUT_SECONDS": "43200",
        "LOGIN_RATE_LIMIT_MAX_REQUESTS": "5",
        "LOGIN_RATE_LIMIT_WINDOW_SECONDS": "60",
        "REFRESH_RATE_LIMIT_MAX_REQUESTS": "10",
        "REFRESH_RATE_LIMIT_WINDOW_SECONDS": "60",
        "REFRESH_IP_RATE_LIMIT_MAX_REQUESTS": "30",
        "REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS": "60",
        "PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS": "5",
        "PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS": "300",
        "PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS": "5",
        "PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS": "300",
        EnvName: EnvValue,
    }

    if not EnvValue:
        settings = load_auth_settings(env)
        assert getattr(settings, _field_name_for_env(EnvName)) > 0
        return

    with pytest.raises(ValueError):
        load_auth_settings(env)


def test_LoadAuthSettingsRejeitaBooleanoInvalido() -> None:
    with pytest.raises(ValueError):
        load_auth_settings({"REFRESH_ROTATION_ENABLED": "talvez"})


def test_LoadAuthSettingsRejeitaBackendDeRateLimitInvalido() -> None:
    with pytest.raises(ValueError, match="RATE_LIMIT_BACKEND"):
        load_auth_settings({"RATE_LIMIT_BACKEND": "arquivo"})


def test_LoadAuthSettingsRejeitaBackendDeUsuarioInvalido() -> None:
    with pytest.raises(ValueError, match="USER_REPOSITORY_BACKEND"):
        load_auth_settings({"USER_REPOSITORY_BACKEND": "arquivo"})


def test_LoadAuthSettingsRejeitaBackendDeSessaoInvalido() -> None:
    with pytest.raises(ValueError, match="SESSION_REPOSITORY_BACKEND"):
        load_auth_settings({"SESSION_REPOSITORY_BACKEND": "arquivo"})


def test_LoadAuthSettingsRejeitaBackendDeRefreshTokenInvalido() -> None:
    with pytest.raises(ValueError, match="REFRESH_TOKEN_REPOSITORY_BACKEND"):
        load_auth_settings({"REFRESH_TOKEN_REPOSITORY_BACKEND": "arquivo"})


def test_LoadAuthSettingsRejeitaBackendDeAuditoriaInvalido() -> None:
    with pytest.raises(ValueError, match="AUDIT_REPOSITORY_BACKEND"):
        load_auth_settings({"AUDIT_REPOSITORY_BACKEND": "arquivo"})


def test_LoadAuthSettingsRejeitaBackendDePasswordResetTokenInvalido() -> None:
    with pytest.raises(ValueError, match="PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND"):
        load_auth_settings({"PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "arquivo"})


def test_LoadAuthSettingsRejeitaBackendPostgresSemDatabaseUrl() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_auth_settings({"USER_REPOSITORY_BACKEND": "postgres"})


def test_LoadAuthSettingsRejeitaBackendDeSessaoPostgresSemDatabaseUrl() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_auth_settings({"SESSION_REPOSITORY_BACKEND": "postgres"})


def test_LoadAuthSettingsRejeitaBackendDeRefreshTokenPostgresSemDatabaseUrl() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_auth_settings({"REFRESH_TOKEN_REPOSITORY_BACKEND": "postgres"})


def test_LoadAuthSettingsRejeitaBackendDeAuditoriaPostgres() -> None:
    # TASK-AUTH-034: a auditoria nao e mais gravada no PostgreSQL (ADR-008).
    with pytest.raises(ValueError, match="AUDIT_REPOSITORY_BACKEND deve ser 'stdout' ou 'memory'"):
        load_auth_settings(
            {
                "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
                "AUDIT_REPOSITORY_BACKEND": "postgres",
            }
        )


def test_LoadAuthSettingsRejeitaBackendDePasswordResetTokenPostgresSemDatabaseUrl() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_auth_settings({"PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres"})


def test_LoadAuthSettingsRejeitaUsuarioDevHabilitadoSemSenha() -> None:
    with pytest.raises(ValueError, match="AUTH_DEV_USER_PASSWORD"):
        load_auth_settings({"AUTH_DEV_USER_ENABLED": "true"})


def test_AuthSettingsReprNaoExpoeSenhaDoUsuarioDev() -> None:
    settings = load_auth_settings(
        {
            "AUTH_DEV_USER_ENABLED": "true",
            "AUTH_DEV_USER_PASSWORD": "Admin@123456",
        }
    )

    assert "Admin@123456" not in repr(settings)


def test_AuthSettingsReprNaoExpoeDatabaseUrl() -> None:
    settings = load_auth_settings(
        {
            "DATABASE_URL": "postgresql+psycopg://sura:senha@postgres:5432/sura",
        }
    )

    assert "senha" not in repr(settings)
    assert "DATABASE_URL" not in repr(settings)


def test_SuraEnvDefaultEhLocal() -> None:
    settings = load_auth_settings({})

    assert settings.sura_env == "local"


def test_SuraEnvLeVariavelDeAmbiente() -> None:
    for env_value in ("local", "test", "development", "production"):
        settings = load_auth_settings(
            {
                "SURA_ENV": env_value,
                "APP_DOWNLOAD_URL": "https://sura.local/app",
                "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
                "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres",
                "REFRESH_TOKEN_PEPPER": "pepper-de-producao",
                "PASSWORD_RESET_PEPPER": "pepper-da-recuperacao",
                "JWT_PRIVATE_KEY_SECRET_ID": "sura/auth-api/jwt-private-key",
                **_SERVICE_TOKEN_SECRETS_ENV,
            }
        )
        assert settings.sura_env == env_value


def test_LoadAuthSettingsRejeitaSuraEnvInvalido() -> None:
    with pytest.raises(ValueError, match="SURA_ENV"):
        load_auth_settings({"SURA_ENV": "staging"})


def test_ProductionComMemoryFalha() -> None:
    with pytest.raises(ValueError, match="PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND"):
        load_auth_settings(
            {
                "SURA_ENV": "production",
                "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "memory",
            }
        )


def test_ProductionComPostgresEhAceito() -> None:
    settings = load_auth_settings(
        {
            "SURA_ENV": "production",
            "APP_DOWNLOAD_URL": "https://sura.local/app",
            "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
            "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres",
            "REFRESH_TOKEN_PEPPER": "pepper-de-producao",
            "PASSWORD_RESET_PEPPER": "pepper-da-recuperacao",
            "JWT_PRIVATE_KEY_SECRET_ID": "sura/auth-api/jwt-private-key",
            **_SERVICE_TOKEN_SECRETS_ENV,
        }
    )

    assert settings.sura_env == "production"
    assert settings.password_reset_token_repository_backend == "postgres"


@pytest.mark.parametrize("env_value", ["local", "test", "development"])
def test_MemoryEhAceitoEmAmbientesNaoProducao(env_value: str) -> None:
    settings = load_auth_settings(
        {
            "SURA_ENV": env_value,
            "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "memory",
            "APP_DOWNLOAD_URL": "https://sura.local/app",
        }
    )

    assert settings.sura_env == env_value
    assert settings.password_reset_token_repository_backend == "memory"


@pytest.mark.parametrize("backend", ["noop", "smtp"])
def test_LoadAuthSettingsAceitaBackendDeEnvioDeEmailDeResetConhecido(backend: str) -> None:
    env = {"PASSWORD_RESET_EMAIL_SENDER_BACKEND": backend}

    if backend == "smtp":
        env["SMTP_HOST"] = "mailpit"
        env["PASSWORD_RESET_EMAIL_FROM"] = "no-reply@sura.local"
        env["APP_DOWNLOAD_URL"] = "https://sura.local/app"

    settings = load_auth_settings(env)

    assert settings.password_reset_email_sender_backend == backend


def test_LoadAuthSettingsRejeitaBackendDeEnvioDeEmailDeResetInvalido() -> None:
    with pytest.raises(ValueError, match="PASSWORD_RESET_EMAIL_SENDER_BACKEND"):
        load_auth_settings({"PASSWORD_RESET_EMAIL_SENDER_BACKEND": "ses"})


def test_LoadAuthSettingsRejeitaSmtpSemConfiguracoesMinimas() -> None:
    with pytest.raises(ValueError, match="SMTP_HOST"):
        load_auth_settings(
            {
                "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
                "PASSWORD_RESET_EMAIL_FROM": "no-reply@sura.local",
            }
        )

    with pytest.raises(ValueError, match="PASSWORD_RESET_EMAIL_FROM"):
        load_auth_settings(
            {
                "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
                "SMTP_HOST": "mailpit",
            }
        )


def test_LoadAuthSettingsRejeitaSmtpComUseTlsEStarttlsSimultaneos() -> None:
    with pytest.raises(ValueError, match="SMTP_USE_TLS e SMTP_STARTTLS"):
        load_auth_settings(
            {
                "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
                "SMTP_HOST": "mailpit",
                "PASSWORD_RESET_EMAIL_FROM": "no-reply@sura.local",
                "SMTP_USE_TLS": "true",
                "SMTP_STARTTLS": "true",
            }
        )


def test_LoadAuthSettingsLeVariaveisDeEnvioDeEmailDeReset() -> None:
    settings = load_auth_settings(
        {
            "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
            "PASSWORD_RESET_EMAIL_FROM": "no-reply@sura.local",
            "SMTP_HOST": "mailpit",
            "SMTP_PORT": "1025",
            "SMTP_USERNAME": "smtp-user",
            "SMTP_PASSWORD": "smtp-pass",
            "SMTP_USE_TLS": "true",
            "SMTP_STARTTLS": "false",
            "SMTP_TIMEOUT_SECONDS": "15",
            "APP_DOWNLOAD_URL": "https://sura.local/app",
        }
    )

    assert settings.password_reset_email_sender_backend == "smtp"
    assert settings.password_reset_email_from == "no-reply@sura.local"
    assert settings.smtp_host == "mailpit"
    assert settings.smtp_port == 1025
    assert settings.smtp_username == "smtp-user"
    assert settings.smtp_password == "smtp-pass"
    assert settings.smtp_use_tls is True
    assert settings.smtp_starttls is False
    assert settings.smtp_timeout_seconds == 15


def test_AuthSettingsReprNaoExpoeSenhaSmtp() -> None:
    settings = load_auth_settings(
        {
            "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
            "PASSWORD_RESET_EMAIL_FROM": "no-reply@sura.local",
            "SMTP_HOST": "mailpit",
            "SMTP_PASSWORD": "segredo-smtp",
            "APP_DOWNLOAD_URL": "https://sura.local/app",
        }
    )

    assert "segredo-smtp" not in repr(settings)


def test_ProductionSemRefreshTokenPepperFalha() -> None:
    # TASK-AUTH-016: o pepper do hash do refresh token vem de segredo gerenciado (ADR-005).
    with pytest.raises(ValueError, match="REFRESH_TOKEN_PEPPER"):
        load_auth_settings(
            {
                "SURA_ENV": "production",
                "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
                "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres",
            }
        )


def test_RefreshTokenPepperLeVariavelENaoApareceNoRepr() -> None:
    settings = load_auth_settings({"REFRESH_TOKEN_PEPPER": "pepper-secreto"})

    assert settings.refresh_token_pepper == "pepper-secreto"
    assert "pepper-secreto" not in repr(settings)


def test_ProductionSemPasswordResetPepperFalha() -> None:
    # TASK-AUTH-027: a chave do HMAC do codigo e do `resetToken` vem de segredo gerenciado.
    with pytest.raises(ValueError, match="PASSWORD_RESET_PEPPER"):
        load_auth_settings(
            {
                "SURA_ENV": "production",
                "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
                "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres",
                "REFRESH_TOKEN_PEPPER": "pepper-de-producao",
            }
        )


def test_PasswordResetPepperNaoApareceNoRepr() -> None:
    settings = load_auth_settings({"PASSWORD_RESET_PEPPER": "pepper-secreto-da-recuperacao"})

    assert settings.password_reset_pepper == "pepper-secreto-da-recuperacao"
    assert "pepper-secreto-da-recuperacao" not in repr(settings)


def test_PasswordResetUrlBaseNaoEhMaisConfiguracao() -> None:
    # O fluxo com link deixou de existir (TASK-AUTH-027, ADR-014).
    assert not hasattr(AuthSettings(), "password_reset_url_base")


def _field_name_for_env(env_name: str) -> str:
    return {
        "ACCESS_TOKEN_TTL_SECONDS": "access_token_ttl_seconds",
        "REFRESH_TOKEN_TTL_SECONDS": "refresh_token_ttl_seconds",
        "SESSION_INACTIVITY_TIMEOUT_SECONDS": "session_inactivity_timeout_seconds",
        "SESSION_ABSOLUTE_TIMEOUT_SECONDS": "session_absolute_timeout_seconds",
        "PASSWORD_RESET_TOKEN_TTL_SECONDS": "password_reset_token_ttl_seconds",
        "PASSWORD_RESET_CODE_TTL_SECONDS": "password_reset_code_ttl_seconds",
        "PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS": (
            "password_verify_code_rate_limit_max_requests"
        ),
        "LOGIN_RATE_LIMIT_MAX_REQUESTS": "login_rate_limit_max_requests",
        "LOGIN_RATE_LIMIT_WINDOW_SECONDS": "login_rate_limit_window_seconds",
        "REFRESH_RATE_LIMIT_MAX_REQUESTS": "refresh_rate_limit_max_requests",
        "REFRESH_RATE_LIMIT_WINDOW_SECONDS": "refresh_rate_limit_window_seconds",
        "REFRESH_IP_RATE_LIMIT_MAX_REQUESTS": "refresh_ip_rate_limit_max_requests",
        "REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS": "refresh_ip_rate_limit_window_seconds",
        "PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS": "password_forgot_rate_limit_max_requests",
        "PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS": (
            "password_forgot_rate_limit_window_seconds"
        ),
        "PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS": "password_reset_rate_limit_max_requests",
        "PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS": (
            "password_reset_rate_limit_window_seconds"
        ),
        "PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS": "password_change_rate_limit_max_requests",
        "PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS": (
            "password_change_rate_limit_window_seconds"
        ),
    }[env_name]


# TASK-AUTH-029: Servico de Usuarios consultado pela auth-api (ADR-025, HLD 5.4).


def test_LoadAuthSettingsUsaPadroesDoServicoDeUsuarios() -> None:
    settings = load_auth_settings({})

    assert settings.users_api_base_url == "http://localhost:8020/api/v1"
    assert settings.users_api_timeout_seconds == 2.0
    assert settings.users_api_max_retries == 1
    assert settings.users_api_circuit_failure_threshold == 5
    assert settings.users_api_circuit_reset_seconds == 30.0


def test_LoadAuthSettingsLeOServicoDeUsuariosDoAmbiente() -> None:
    settings = load_auth_settings(
        {
            "USERS_API_BASE_URL": " http://toxiproxy:8667 ",
            "USERS_API_TIMEOUT_SECONDS": "0.5",
            "USERS_API_MAX_RETRIES": "0",
            "USERS_API_CIRCUIT_FAILURE_THRESHOLD": "3",
            "USERS_API_CIRCUIT_RESET_SECONDS": "10",
        }
    )

    assert settings.users_api_base_url == "http://toxiproxy:8667"
    assert settings.users_api_timeout_seconds == 0.5
    assert settings.users_api_max_retries == 0
    assert settings.users_api_circuit_failure_threshold == 3
    assert settings.users_api_circuit_reset_seconds == 10.0


@pytest.mark.parametrize(
    ("EnvName", "EnvValue"),
    [
        ("USERS_API_TIMEOUT_SECONDS", "0"),
        ("USERS_API_TIMEOUT_SECONDS", "abc"),
        ("USERS_API_MAX_RETRIES", "-1"),
        ("USERS_API_CIRCUIT_FAILURE_THRESHOLD", "0"),
        ("USERS_API_CIRCUIT_RESET_SECONDS", "-5"),
    ],
)
def test_LoadAuthSettingsRejeitaServicoDeUsuariosInvalido(EnvName: str, EnvValue: str) -> None:
    with pytest.raises(ValueError, match=EnvName):
        load_auth_settings({EnvName: EnvValue})


# --------------------------------------------------------------------------------------
# Link de download do e-mail do convite (TASK-AUTH-041, ADR-026)
# --------------------------------------------------------------------------------------

_PRODUCTION_ENV = {
    "SURA_ENV": "production",
    "DATABASE_URL": "postgresql+psycopg://sura:sura@postgres:5432/sura",
    "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND": "postgres",
    "REFRESH_TOKEN_PEPPER": "pepper-de-producao",
    "PASSWORD_RESET_PEPPER": "pepper-da-recuperacao",
    "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
    "PASSWORD_RESET_EMAIL_FROM": "no-reply@sura.local",
    "SMTP_HOST": "smtp.exemplo.com",
    "JWT_PRIVATE_KEY_SECRET_ID": "sura/auth-api/jwt-private-key",
    **_SERVICE_TOKEN_SECRETS_ENV,
}


def test_LinkDeDownloadEhLidoDaConfiguracao() -> None:
    settings = load_auth_settings({**_PRODUCTION_ENV, "APP_DOWNLOAD_URL": "https://exemplo.com/app"})

    assert settings.app_download_url == "https://exemplo.com/app"


@pytest.mark.parametrize("env_value", ["development", "production"])
def test_SemLinkDeDownloadNaoIniciaForaDoLocalEDoTeste(env_value: str) -> None:
    # Mesmo com o envio noop: em homologacao e producao o link e sempre obrigatorio.
    with pytest.raises(ValueError, match="APP_DOWNLOAD_URL"):
        load_auth_settings(
            {**_PRODUCTION_ENV, "SURA_ENV": env_value, "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "noop"}
        )

    with pytest.raises(ValueError, match="APP_DOWNLOAD_URL"):
        load_auth_settings({**_PRODUCTION_ENV, "SURA_ENV": env_value, "APP_DOWNLOAD_URL": "  "})


@pytest.mark.parametrize("env_value", ["local", "test"])
def test_SemLinkDeDownloadComSmtpNaoIniciaNemNoLocal(env_value: str) -> None:
    with pytest.raises(ValueError, match="APP_DOWNLOAD_URL"):
        load_auth_settings(
            {
                "SURA_ENV": env_value,
                "PASSWORD_RESET_EMAIL_SENDER_BACKEND": "smtp",
                "PASSWORD_RESET_EMAIL_FROM": "no-reply@sura.local",
                "SMTP_HOST": "mailpit",
            }
        )


@pytest.mark.parametrize("env_value", ["local", "test"])
def test_SemLinkDeDownloadComNoopSobeNoLocalENoTeste(env_value: str) -> None:
    settings = load_auth_settings({"SURA_ENV": env_value})

    assert settings.app_download_url == ""


def test_LinkDeDownloadPrecisaSerUrlHttp() -> None:
    with pytest.raises(ValueError, match="APP_DOWNLOAD_URL deve ser uma URL"):
        load_auth_settings({"APP_DOWNLOAD_URL": "sura.local/app"})


# --- SPEC-003, T002: bloqueio de login e proxies confiaveis -----------------------------


def test_BloqueioDeLoginEProxiesTemOsPadroesDoDataModel() -> None:
    settings = load_auth_settings({})

    assert settings.login_lockout_max_failures == 5
    assert settings.login_lockout_duration_seconds == 300
    assert settings.login_lockout_failure_window_seconds == 900
    assert settings.login_lockout_notice_interval_seconds == 3600
    assert settings.trusted_proxy_cidrs == ()


def test_BloqueioDeLoginEProxiesLeemAsVariaveis() -> None:
    settings = load_auth_settings(
        {
            "LOGIN_LOCKOUT_MAX_FAILURES": "3",
            "LOGIN_LOCKOUT_DURATION_SECONDS": "120",
            "LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS": "600",
            "LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS": "1800",
            "TRUSTED_PROXY_CIDRS": " 10.0.0.0/16, 192.168.1.10 ,fd00::/8",
        }
    )

    assert settings.login_lockout_max_failures == 3
    assert settings.login_lockout_duration_seconds == 120
    assert settings.login_lockout_failure_window_seconds == 600
    assert settings.login_lockout_notice_interval_seconds == 1800
    # Um endereco sozinho vira a rede de um endereco so.
    assert settings.trusted_proxy_cidrs == ("10.0.0.0/16", "192.168.1.10/32", "fd00::/8")


@pytest.mark.parametrize(
    "EnvName",
    [
        "LOGIN_LOCKOUT_MAX_FAILURES",
        "LOGIN_LOCKOUT_DURATION_SECONDS",
        "LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS",
        "LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS",
    ],
)
@pytest.mark.parametrize("EnvValue", ["0", "-1", "abc", "2.5"])
def test_BloqueioDeLoginRecusaValorQueNaoEInteiroPositivo(EnvName: str, EnvValue: str) -> None:
    with pytest.raises(ValueError, match=EnvName):
        load_auth_settings({EnvName: EnvValue})


@pytest.mark.parametrize(
    "EnvValue",
    ["abc", "10.0.0.0/33", "10.0.0.1/16", "300.0.0.0/8", "10.0.0.0/16,,nao-e-rede"],
)
def test_ProxiesConfiaveisRecusamRedeInvalida(EnvValue: str) -> None:
    with pytest.raises(ValueError, match="TRUSTED_PROXY_CIDRS"):
        load_auth_settings({"TRUSTED_PROXY_CIDRS": EnvValue})


# --------------------------------------------------------------------------------------
# Token de servico (SPEC-004, T001): chave de assinatura propria e hashes dos segredos
# dos servicos cadastrados (ADR-031; pesquisa, R2 e R3)
# --------------------------------------------------------------------------------------


def test_TokenDeServicoUsaPadroesVazios() -> None:
    settings = load_auth_settings({})

    assert settings.service_token_private_key_secret_id == ""
    assert settings.service_token_private_key_file == ""
    assert settings.service_token_additional_public_key_files == ()
    assert settings.service_client_secret_hashes_secret_id == ""
    assert settings.service_client_secret_hashes_file == ""


def test_TokenDeServicoLeVariaveisDeAmbiente() -> None:
    settings = load_auth_settings(
        {
            "SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID": "sura/auth-api/service-token-private-key",
            "SERVICE_TOKEN_PRIVATE_KEY_FILE": " segredos/auth-service-token-private-key.pem ",
            "SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES": (
                "segredos/servico-anterior-1.pem, segredos/servico-anterior-2.pem"
            ),
            "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID": "sura/auth-api/service-client-secret-hashes",
            "SERVICE_CLIENT_SECRET_HASHES_FILE": "segredos/service-client-secret-hashes.json",
        }
    )

    assert settings.service_token_private_key_secret_id == "sura/auth-api/service-token-private-key"
    assert settings.service_token_private_key_file == "segredos/auth-service-token-private-key.pem"
    assert settings.service_token_additional_public_key_files == (
        "segredos/servico-anterior-1.pem",
        "segredos/servico-anterior-2.pem",
    )
    assert (
        settings.service_client_secret_hashes_secret_id
        == "sura/auth-api/service-client-secret-hashes"
    )
    assert settings.service_client_secret_hashes_file == "segredos/service-client-secret-hashes.json"


@pytest.mark.parametrize("env_value", ["local", "test", "development"])
def test_TokenDeServicoAceitaArquivosForaDeProducao(env_value: str) -> None:
    settings = load_auth_settings(
        {
            **_PRODUCTION_ENV,
            "SURA_ENV": env_value,
            "APP_DOWNLOAD_URL": "https://sura.local/app",
            "SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID": "",
            "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID": "",
            "SERVICE_TOKEN_PRIVATE_KEY_FILE": "segredos/auth-service-token-private-key.pem",
            "SERVICE_CLIENT_SECRET_HASHES_FILE": "segredos/service-client-secret-hashes.json",
        }
    )

    assert settings.service_token_private_key_file == "segredos/auth-service-token-private-key.pem"
    assert settings.service_client_secret_hashes_file == "segredos/service-client-secret-hashes.json"


@pytest.mark.parametrize("env_value", ["local", "test", "development"])
def test_TokenDeServicoSobeSemOrigemForaDeProducao(env_value: str) -> None:
    # Sem arquivo nem segredo, a carga da chave decide (T006): temporaria so em `local`
    # e `test`. Sem hashes, todo servico e recusado na emissao (data-model.md).
    settings = load_auth_settings(
        {
            **_PRODUCTION_ENV,
            "SURA_ENV": env_value,
            "APP_DOWNLOAD_URL": "https://sura.local/app",
            "SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID": "",
            "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID": "",
        }
    )

    assert settings.service_token_private_key_secret_id == ""
    assert settings.service_client_secret_hashes_secret_id == ""


def test_ProductionSemSegredoDaChaveDoTokenDeServicoFalha() -> None:
    with pytest.raises(ValueError, match="SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID"):
        load_auth_settings(
            {
                **_PRODUCTION_ENV,
                "APP_DOWNLOAD_URL": "https://sura.local/app",
                "SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID": "",
            }
        )


def test_ProductionComArquivoDaChaveDoTokenDeServicoFalha() -> None:
    with pytest.raises(ValueError, match="SERVICE_TOKEN_PRIVATE_KEY_FILE"):
        load_auth_settings(
            {
                **_PRODUCTION_ENV,
                "APP_DOWNLOAD_URL": "https://sura.local/app",
                "SERVICE_TOKEN_PRIVATE_KEY_FILE": "segredos/auth-service-token-private-key.pem",
            }
        )


def test_ProductionSemSegredoDosHashesDosServicosFalha() -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET_HASHES_SECRET_ID"):
        load_auth_settings(
            {
                **_PRODUCTION_ENV,
                "APP_DOWNLOAD_URL": "https://sura.local/app",
                "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID": "",
            }
        )


def test_ProductionComArquivoDosHashesDosServicosFalha() -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET_HASHES_FILE"):
        load_auth_settings(
            {
                **_PRODUCTION_ENV,
                "APP_DOWNLOAD_URL": "https://sura.local/app",
                "SERVICE_CLIENT_SECRET_HASHES_FILE": "segredos/service-client-secret-hashes.json",
            }
        )


def test_ProductionComSegredosDoTokenDeServicoEhAceito() -> None:
    settings = load_auth_settings({**_PRODUCTION_ENV, "APP_DOWNLOAD_URL": "https://sura.local/app"})

    assert settings.service_token_private_key_secret_id == "sura/auth-api/service-token-private-key"
    assert (
        settings.service_client_secret_hashes_secret_id
        == "sura/auth-api/service-client-secret-hashes"
    )
