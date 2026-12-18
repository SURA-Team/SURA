"""Fixtures compartilhadas dos testes do chat-api."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, build_chat_app
from chat_database import (
    POSTGRES_URL_ENV,
    migrate_from_scratch,
    new_engine,
    postgres_url,
    truncate_except_general_channel,
)
from chat_realtime import wait_listening
from chat_receipts import StatusReader
from sqlalchemy import Engine
from sqlalchemy.orm import Session


@pytest.fixture(scope="session")
def chat_engine() -> Iterator[Engine]:
    """Banco migrado do zero uma vez por sessao; pula sem `CHAT_TEST_POSTGRES_URL`."""

    if not os.environ.get(POSTGRES_URL_ENV):
        pytest.skip(f"Defina {POSTGRES_URL_ENV} para rodar contra um PostgreSQL de verdade.")
    engine = new_engine()
    migrate_from_scratch(engine, postgres_url())
    yield engine
    engine.dispose()


@pytest.fixture
def clean_engine(chat_engine: Engine) -> Engine:
    truncate_except_general_channel(chat_engine)
    return chat_engine


@pytest.fixture
def session(clean_engine: Engine) -> Iterator[Session]:
    with Session(clean_engine, expire_on_commit=False) as db_session:
        yield db_session


@pytest.fixture
def chat_app(clean_engine: Engine) -> ChatTestApp:
    """App real com o banco de teste limpo e dubles das outras dependencias."""

    return build_chat_app(clean_engine)


@pytest.fixture
def realtime_app(clean_engine: Engine) -> Iterator[ChatTestApp]:
    """App com o tempo real ligado ao banco de teste e a escuta `LISTEN` ja escutando."""

    app = build_chat_app(clean_engine, realtime=True, database_url=postgres_url())
    with app.client:
        wait_listening(app)
        yield app


@pytest.fixture
def request_status() -> StatusReader:
    """`RequestStatusReader` falso (SPEC-025, T014): o estado de Solicitacoes da SPEC-023
    simulado ate o merge do #160; sem estado definido, a conversa conta como aceita."""

    return StatusReader()
