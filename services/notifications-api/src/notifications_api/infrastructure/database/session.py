"""Factories sincronas de conexao PostgreSQL via SQLAlchemy."""

from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine(database_url: str, **engine_options: Any) -> Engine:
    """Cria engine SQLAlchemy sincrono para o notifications-api."""

    normalized_url = database_url.strip()
    if normalized_url.startswith("postgresql://"):
        normalized_url = f"postgresql+psycopg://{normalized_url.removeprefix('postgresql://')}"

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
