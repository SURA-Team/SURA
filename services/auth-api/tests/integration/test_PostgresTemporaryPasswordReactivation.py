"""Senha temporaria da reativacao contra um PostgreSQL de verdade (SPEC-016, cenario 1.4).

Rodam so quando AUTH_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco e
criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.temporary_password import (
    REISSUED_REASON,
    TemporaryPassword,
    TemporaryPasswordPurpose,
)
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    PostgresCredentialRepository,
    PostgresTemporaryPasswordRepository,
)

POSTGRES_URL = os.environ.get("AUTH_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
USER_ID = "user-fabio"
REACTIVATION = TemporaryPasswordPurpose.REACTIVATION

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina AUTH_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    # Sem o arquivo, o `fileConfig` do env.py nao desliga os loggers usados por outros testes.
    config.config_file_name = None
    return config


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")

    try:
        yield create_session_factory(engine)
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


@pytest.fixture
def repository(factory: sessionmaker[Session]) -> PostgresTemporaryPasswordRepository:
    """Fabio com a senha definitiva de antes da inativacao e uma temporaria ainda vigente."""

    PostgresCredentialRepository(factory).save(
        UserCredential(USER_ID, "hash-definitiva", ("recepcao",))
    )
    repository = PostgresTemporaryPasswordRepository(factory)
    repository.issue(_issue("convite-1"), before_commit=lambda: None)
    return repository


def _issue(key: str, issued_at: datetime = NOW) -> TemporaryPassword:
    return TemporaryPassword.issue(
        temporary_password_id=f"tp-{key}-{issued_at.timestamp()}",
        user_id=USER_ID,
        password_hash=f"hash-{key}",
        idempotency_key=key,
        issued_at=issued_at,
    )


def _credential(factory: sessionmaker[Session]) -> UserCredential:
    credential = PostgresCredentialRepository(factory).get_by_id(USER_ID)
    assert credential is not None
    return credential


def test_ReativacaoApagaADefinitivaEInvalidaAAnteriorNaMesmaTransacao(
    factory: sessionmaker[Session], repository: PostgresTemporaryPasswordRepository
) -> None:
    """Cenario 1.4: quem le de fora nao ve nada antes do commit; depois, tudo de uma vez."""
    later = NOW + timedelta(hours=1)
    during: list[tuple[str | None, str]] = []

    def observe_from_outside() -> None:
        during.append(
            (_credential(factory).password_hash, repository.find_active(USER_ID).idempotency_key)
        )

    issued = repository.issue(
        _issue("reativacao-1", later), before_commit=observe_from_outside, purpose=REACTIVATION
    )

    assert during == [("hash-definitiva", "convite-1")]
    assert _credential(factory) == UserCredential(USER_ID, None, ("recepcao",))
    assert repository.has_definitive_password(USER_ID) is False
    assert repository.find_active(USER_ID) == issued
    old = repository.find_by_idempotency_key(USER_ID, "convite-1")
    assert (old.invalidated_at, old.invalidation_reason) == (later, REISSUED_REASON)


def test_FalhaNoEnvioDesfazTudo(
    factory: sessionmaker[Session], repository: PostgresTemporaryPasswordRepository
) -> None:
    """E-mail da reativacao: falha no envio nao apaga a definitiva nem deixa senha nova valida."""

    def fail() -> None:
        raise ConnectionRefusedError("SMTP fora do ar")

    with pytest.raises(ConnectionRefusedError):
        repository.issue(_issue("reativacao-1"), before_commit=fail, purpose=REACTIVATION)

    assert _credential(factory).password_hash == "hash-definitiva"
    assert repository.has_definitive_password(USER_ID) is True
    assert repository.find_active(USER_ID).idempotency_key == "convite-1"
    assert repository.find_by_idempotency_key(USER_ID, "reativacao-1") is None


def test_RepeticaoDevolveAEmissaoOriginalSemOutroEnvio(
    repository: PostgresTemporaryPasswordRepository,
) -> None:
    """Cenarios 1.4 e 2.4: a mesma chave nao gera outra senha nem outro e-mail."""
    sent: list[str] = []
    first = repository.issue(
        _issue("reativacao-1"), before_commit=lambda: sent.append("1"), purpose=REACTIVATION
    )

    again = repository.issue(
        _issue("reativacao-1", NOW + timedelta(minutes=5)),
        before_commit=lambda: sent.append("2"),
        purpose=REACTIVATION,
    )

    assert again == first
    assert sent == ["1"]


def test_MesmaChaveEmParaleloEnviaUmEmailSo(
    repository: PostgresTemporaryPasswordRepository,
) -> None:
    """Cenario 2.4: a segunda chamada espera a trava da linha do usuario e acha a primeira."""
    sending = Event()
    release = Event()
    sent: list[str] = []

    def slow_send() -> None:
        sent.append("1")
        sending.set()
        assert release.wait(timeout=10)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(
            repository.issue, _issue("reativacao-1"), slow_send, purpose=REACTIVATION
        )
        assert sending.wait(timeout=10)
        second = pool.submit(
            repository.issue,
            _issue("reativacao-1", NOW + timedelta(seconds=1)),
            lambda: sent.append("2"),
            purpose=REACTIVATION,
        )
        release.set()

        assert second.result(timeout=10) == first.result(timeout=10)

    assert sent == ["1"]
