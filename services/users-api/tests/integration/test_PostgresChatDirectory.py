"""Diretorio de colaboradores do Chat contra um PostgreSQL de verdade (SPEC-022, T023).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.user import UserStatus
from users_api.infrastructure.database import (
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_chat_directory import PostgresChatDirectory

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    factory = create_session_factory(create_database_engine(POSTGRES_URL or ""))
    with factory.begin() as session:
        session.add_all(
            [
                UserModel(
                    id="ativo",
                    email="ativo@exemplo.com",
                    status="active",
                    first_name="Ana",
                    last_name="Souza",
                    phone="+5541999998888",
                    photo_file_id="file-1",
                ),
                UserModel(
                    id="inativo",
                    email="inativo@exemplo.com",
                    status="inactive",
                    first_name="Bruno",
                    last_name="Costa",
                ),
                UserModel(id="convidado", email="convidado@exemplo.com", status="invited"),
            ]
        )
        session.flush()
        session.add_all(
            [
                UserOfficialLinkModel(
                    user_id="ativo",
                    property_id="property-1",
                    sector_id="sector-1",
                    job_title_id="job-1",
                ),
                UserOfficialLinkModel(
                    user_id="inativo",
                    property_id="property-2",
                    sector_id="sector-2",
                    job_title_id="job-2",
                ),
            ]
        )
    yield factory
    command.downgrade(_alembic(), "base")


def test_ListaSoOsAtivosComOVinculoESemContato(factory: sessionmaker[Session]) -> None:
    [entry] = PostgresChatDirectory(factory).list_active()

    assert entry.user_id == "ativo"
    assert entry.name == "Ana Souza"
    assert entry.status is UserStatus.ACTIVE
    assert entry.photo_file_id == "file-1"
    assert (entry.property_id, entry.sector_id, entry.job_title_id) == (
        "property-1",
        "sector-1",
        "job-1",
    )
    assert not any(hasattr(entry, field) for field in ("email", "phone", "cpf"))


def test_ConsultaPorIdentificadorEmQualquerSituacao(factory: sessionmaker[Session]) -> None:
    entries = {
        entry.user_id: entry
        for entry in PostgresChatDirectory(factory).find_by_ids(
            ["inativo", "convidado", "nao-existe"]
        )
    }

    assert set(entries) == {"inativo", "convidado"}
    # A inativacao encerra o vinculo (RN-USER-82).
    assert entries["inativo"].property_id is None and entries["inativo"].job_title_id is None
    # Sem autocadastro, ainda sem nome.
    assert entries["convidado"].name is None


def test_ConsultaSemIdentificadoresNaoVaiAoBanco(factory: sessionmaker[Session]) -> None:
    assert PostgresChatDirectory(factory).find_by_ids([]) == ()


def test_FiltraPelaPropriedadeDoVinculoVigente(factory: sessionmaker[Session]) -> None:
    # SPEC-035, T045: o inativo da property-2 tem os ids guardados, mas o vinculo encerrado.
    directory = PostgresChatDirectory(factory)

    assert [entry.user_id for entry in directory.list_active("property-1")] == ["ativo"]
    assert directory.list_active("property-2") == ()
    assert directory.list_active("property-inexistente") == ()


def test_InativoSaiSemSetor(factory: sessionmaker[Session]) -> None:
    [entry] = PostgresChatDirectory(factory).find_by_ids(["inativo"])

    assert (entry.property_id, entry.sector_id, entry.job_title_id) == (None, None, None)
