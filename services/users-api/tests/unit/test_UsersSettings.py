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


def test_UrlDoBancoNaoApareceNaRepresentacao() -> None:
    assert "segredo" not in repr(UsersSettings(database_url="postgresql://u:segredo@h/db"))
