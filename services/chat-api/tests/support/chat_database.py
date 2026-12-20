"""Banco PostgreSQL descartavel para os testes do chat-api.

Os testes que usam o banco rodam so com `CHAT_TEST_POSTGRES_URL` apontando para um banco
vazio e descartavel, de preferencia com o usuario da aplicacao (dono do banco, sem ser
superusuario), por exemplo:

    CHAT_TEST_POSTGRES_URL=postgresql+psycopg://sura_chat:SENHA@127.0.0.1:5432/chat_test

O esquema `public` e recriado e as migracoes sao aplicadas do zero a cada sessao de testes.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

from chat_api.infrastructure.database import create_database_engine

POSTGRES_URL_ENV = "CHAT_TEST_POSTGRES_URL"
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
        connection.execute(text("DROP FUNCTION IF EXISTS conversation_history_append_only()"))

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


def truncate_except_general_channel(engine: Engine) -> None:
    """Limpa os dados entre testes, mantendo o canal geral criado pela migracao.

    O historico so aceita inclusao: o gatilho de protecao e desligado so durante a limpeza,
    o que exige ser o dono da tabela.
    """

    with engine.begin() as connection:
        # A exclusao das conversas confere a chave estrangeira do historico com
        # `FOR KEY SHARE`, que exige UPDATE no historico. A aplicacao nunca apaga
        # conversas; so a limpeza dos testes precisa do privilegio, devolvido no fim.
        connection.execute(text("ALTER TABLE conversation_history DISABLE TRIGGER USER"))
        connection.execute(
            text("GRANT UPDATE, DELETE ON conversation_history TO CURRENT_USER")
        )
        try:
            connection.execute(text("DELETE FROM conversation_history"))
            # SPEC-032: as previas sem mensagem nao saem pelo `ON DELETE CASCADE`.
            connection.execute(text("DELETE FROM link_previews"))
            connection.execute(text("DELETE FROM link_preview_image_fetches"))
            connection.execute(text("DELETE FROM messages"))
            # SPEC-029: os anexos saem com as mensagens (CASCADE); os desvinculos
            # pendentes nao tem chave para `messages`.
            connection.execute(text("DELETE FROM pending_file_unlinks"))
            # SPEC-034: fixadas e marcacoes saem com as mensagens (CASCADE); as categorias
            # nao sao ligadas a uma mensagem.
            connection.execute(text("DELETE FROM message_categories"))
            connection.execute(text("DELETE FROM realtime_tickets"))
            # SPEC-027: linhas de presenca (tabela UNLOGGED, sem chave estrangeira).
            connection.execute(text("DELETE FROM chat_presence_connections"))
            # SPEC-028: o pedido de envio dos avisos.
            connection.execute(text("DELETE FROM notification_outbox"))
            connection.execute(text("DELETE FROM conversation_participants"))
            connection.execute(
                text("DELETE FROM conversations WHERE channel_kind IS DISTINCT FROM 'general'")
            )
            # O canal geral fica, sem as mensagens dos testes anteriores.
            connection.execute(text("UPDATE conversations SET last_seq = 0"))
            connection.execute(text("DELETE FROM chat_members"))
        finally:
            connection.execute(
                text("REVOKE UPDATE, DELETE ON conversation_history FROM CURRENT_USER")
            )
            connection.execute(text("ALTER TABLE conversation_history ENABLE TRIGGER USER"))


def new_engine() -> Engine:
    return create_database_engine(postgres_url())
