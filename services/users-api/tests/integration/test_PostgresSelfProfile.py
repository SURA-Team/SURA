"""Autocadastro contra um PostgreSQL de verdade (TASK-USER-021).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import CpfAlreadyInUseError, UserInvalidStateError
from users_api.domain.registration import PersonalAddress, Registration
from users_api.infrastructure.database import (
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_self_profile_repository import (
    PostgresSelfProfileRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
REGISTRATION = Registration(
    first_name="Adriana",
    last_name="Almeida",
    cpf="11144477735",
    # Forma gravada da SPEC-021: so os digitos, sem o +55.
    phone="41999998888",
    address=PersonalAddress("80010000", "Rua XV de Novembro", "Centro", "Curitiba", "PR"),
)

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
                UserModel(id="convidado", email="convidado@exemplo.com", status="invited"),
                UserModel(id="outro", email="outro@exemplo.com", status="registration_pending"),
            ]
        )
    yield factory
    command.downgrade(_alembic(), "base")


def test_PassagemACadastroPendenteSoAconteceUmaVez(factory: sessionmaker[Session]) -> None:
    repository = PostgresSelfProfileRepository(factory)

    assert repository.start_registration("convidado") is True
    assert repository.start_registration("convidado") is False


def test_AutocadastroGravaOsDadosEPassaAAtivo(factory: sessionmaker[Session]) -> None:
    repository = PostgresSelfProfileRepository(factory)
    repository.start_registration("convidado")

    repository.complete("convidado", REGISTRATION, NOW, lambda: None)

    data = repository.personal_data("convidado")
    assert data is not None
    assert data.cpf == "11144477735"
    assert data.address == REGISTRATION.address
    assert data.registered_at == NOW
    with factory() as session:
        assert session.get(UserModel, "convidado").status == "active"


def test_FalhaAntesDaConfirmacaoNaoGravaNada(factory: sessionmaker[Session]) -> None:
    repository = PostgresSelfProfileRepository(factory)

    def fail() -> None:
        raise RuntimeError("arquivos fora do ar")

    with pytest.raises(RuntimeError):
        repository.complete("outro", REGISTRATION, NOW, fail)

    with factory() as session:
        user = session.get(UserModel, "outro")
        assert user.status == "registration_pending"
        assert user.cpf is None


def test_CpfDeOutroUsuarioERecusado(factory: sessionmaker[Session]) -> None:
    repository = PostgresSelfProfileRepository(factory)
    repository.complete("outro", REGISTRATION, NOW, lambda: None)
    repository.start_registration("convidado")

    with pytest.raises(CpfAlreadyInUseError):
        repository.complete("convidado", REGISTRATION, NOW, lambda: None)


def test_ConvidadoSemPassagemNaoConcluiOAutocadastro(factory: sessionmaker[Session]) -> None:
    with pytest.raises(UserInvalidStateError):
        PostgresSelfProfileRepository(factory).complete(
            "convidado", REGISTRATION, NOW, lambda: None
        )
