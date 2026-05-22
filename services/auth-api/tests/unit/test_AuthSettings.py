from __future__ import annotations

import pytest

from auth_api.settings import AuthSettings, load_auth_settings


def test_LoadAuthSettingsUsaValoresPadraoDaPoliticaAtual() -> None:
    settings = load_auth_settings({})

    assert settings == AuthSettings(
        access_token_ttl_seconds=900,
        refresh_token_ttl_seconds=86400,
        session_ttl_seconds=3600,
        session_activity_prompt_after_seconds=2700,
        jwt_secret="dev-only-jwt-secret",
        refresh_secret="dev-only-refresh-secret",
        jwt_algorithm="HS256",
        refresh_rotation_enabled=True,
    )


def test_LoadAuthSettingsLeVariaveisDeAmbiente() -> None:
    settings = load_auth_settings(
        {
            "ACCESS_TOKEN_TTL_SECONDS": "901",
            "REFRESH_TOKEN_TTL_SECONDS": "86401",
            "SESSION_TTL_SECONDS": "3601",
            "SESSION_ACTIVITY_PROMPT_AFTER_SECONDS": "2701",
            "JWT_SECRET": "jwt-secret-test",
            "REFRESH_SECRET": "refresh-secret-test",
            "JWT_ALGORITHM": "HS256",
            "REFRESH_ROTATION_ENABLED": "false",
        }
    )

    assert settings.access_token_ttl_seconds == 901
    assert settings.refresh_token_ttl_seconds == 86401
    assert settings.session_ttl_seconds == 3601
    assert settings.session_activity_prompt_after_seconds == 2701
    assert settings.jwt_secret == "jwt-secret-test"
    assert settings.refresh_secret == "refresh-secret-test"
    assert settings.jwt_algorithm == "HS256"
    assert settings.refresh_rotation_enabled is False


@pytest.mark.parametrize(
    ("EnvName", "EnvValue"),
    [
        ("ACCESS_TOKEN_TTL_SECONDS", "0"),
        ("REFRESH_TOKEN_TTL_SECONDS", "-1"),
        ("SESSION_TTL_SECONDS", "abc"),
        ("SESSION_ACTIVITY_PROMPT_AFTER_SECONDS", ""),
    ],
)
def test_LoadAuthSettingsRejeitaTtlsInvalidosQuandoInformados(EnvName: str, EnvValue: str) -> None:
    env = {
        "ACCESS_TOKEN_TTL_SECONDS": "900",
        "REFRESH_TOKEN_TTL_SECONDS": "86400",
        "SESSION_TTL_SECONDS": "3600",
        "SESSION_ACTIVITY_PROMPT_AFTER_SECONDS": "2700",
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


def _field_name_for_env(env_name: str) -> str:
    return {
        "ACCESS_TOKEN_TTL_SECONDS": "access_token_ttl_seconds",
        "REFRESH_TOKEN_TTL_SECONDS": "refresh_token_ttl_seconds",
        "SESSION_TTL_SECONDS": "session_ttl_seconds",
        "SESSION_ACTIVITY_PROMPT_AFTER_SECONDS": "session_activity_prompt_after_seconds",
    }[env_name]
