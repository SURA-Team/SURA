"""Ambiente Alembic do tasks-api."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from tasks_api.infrastructure.database import Base
from tasks_api.settings import load_tasks_settings

config = context.config

if config.config_file_name is not None:
    # Sem desligar os loggers que ja existem: a auditoria gravada pelas migracoes
    # (ADR-008) e os loggers dos testes continuam ativos depois do upgrade.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    database_url = load_tasks_settings().database_url

    if not database_url:
        raise RuntimeError("DATABASE_URL deve ser informado para executar migrations.")

    return database_url


def run_migrations_offline() -> None:
    """Executa migrations sem conexao ativa."""

    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Executa migrations com conexao ativa."""

    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = _database_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
