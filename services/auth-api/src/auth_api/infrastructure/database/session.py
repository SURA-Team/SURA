"""Factories sincronas de conexao PostgreSQL via SQLAlchemy."""

from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def normalize_sqlalchemy_database_url(database_url: str) -> str:
    """Garante uso de psycopg 3 quando a URL PostgreSQL vier sem driver."""

    if database_url.startswith("postgresql://"):
        return f"postgresql+psycopg://{database_url.removeprefix('postgresql://')}"

    return database_url


def create_database_engine(database_url: str, **engine_options: Any) -> Engine:
    """Cria engine SQLAlchemy sincrono para o auth-api."""

    normalized_url = normalize_sqlalchemy_database_url(database_url.strip())

    if not normalized_url:
        raise ValueError("DATABASE_URL deve ser informado para criar a conexao com PostgreSQL.")

    return create_engine(
        normalized_url,
        pool_pre_ping=engine_options.pop("pool_pre_ping", True),
        **engine_options,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Cria factory de sessoes sincronas SQLAlchemy."""

    return sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def check_database_connection(engine: Engine) -> None:
    """Executa uma consulta minima para validar conectividade."""

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
