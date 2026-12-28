"""Banco PostgreSQL descartavel para os testes do tasks-api.

Os testes que usam o banco rodam so com `TASKS_TEST_POSTGRES_URL` apontando para um banco
vazio e descartavel, de preferencia com o usuario dono do banco (sem ser superusuario),
por exemplo:

    TASKS_TEST_POSTGRES_URL=postgresql+psycopg://sura_tarefas:SENHA@127.0.0.1:5432/tasks_test

O esquema `public` e recriado e as migracoes sao aplicadas do zero a cada sessao de testes.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

from tasks_api.infrastructure.database import create_database_engine

POSTGRES_URL_ENV = "TASKS_TEST_POSTGRES_URL"
SERVICE_ROOT = Path(__file__).resolve().parents[2]

requires_postgres = pytest.mark.skipif(
    not os.environ.get(POSTGRES_URL_ENV),
    reason=f"Defina {POSTGRES_URL_ENV} para rodar contra um PostgreSQL de verdade.",
)


def postgres_url() -> str:
    return os.environ[POSTGRES_URL_ENV]


def migrate_from_scratch(engine: Engine, database_url: str) -> None:
    """Recria o esquema `public` e aplica as migracoes ate a ultima."""

    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
        # Como no `public` de um banco novo: todos usam o esquema, e as permissoes de cada
        # tabela vem da migracao. Sem isso, os papeis do servico nem enxergam as tabelas.
        connection.execute(text("GRANT USAGE ON SCHEMA public TO PUBLIC"))

    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    try:
        command.upgrade(config, "head")
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


def truncate_all(engine: Engine) -> None:
    """Limpa os dados entre testes; o historico primeiro, pela chave estrangeira."""

    with engine.begin() as connection:
        connection.execute(text("DELETE FROM notification_outbox"))
        connection.execute(text("DELETE FROM task_history"))
        connection.execute(text("DELETE FROM tasks"))


def new_engine() -> Engine:
    return create_database_engine(postgres_url())
