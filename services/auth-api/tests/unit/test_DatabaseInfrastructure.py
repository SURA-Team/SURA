from __future__ import annotations

import pytest
from sqlalchemy import text

from auth_api.infrastructure.database import (
    Base,
    check_database_connection,
    create_database_engine,
    create_session_factory,
    normalize_sqlalchemy_database_url,
)


def test_BaseMetadataPossuiTabelasAteTaskAuth027() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "devices",
        "sessions",
        "refresh_tokens",
        "password_reset_requests",
        "temporary_passwords",
    }


def test_NormalizeSqlalchemyDatabaseUrlUsaPsycopg3QuandoDriverNaoVemNaUrl() -> None:
    database_url = normalize_sqlalchemy_database_url(
        "postgresql://sura:senha@postgres:5432/sura"
    )

    assert database_url == "postgresql+psycopg://sura:senha@postgres:5432/sura"


def test_CreateDatabaseEngineRejeitaDatabaseUrlVazia() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        create_database_engine("")


def test_CreateDatabaseEngineSessionFactoryEHealthcheckSincronos() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    session_factory = create_session_factory(engine)

    assert engine.dialect.is_async is False
    check_database_connection(engine)

    with session_factory() as session:
        assert session.execute(text("SELECT 1")).scalar_one() == 1
