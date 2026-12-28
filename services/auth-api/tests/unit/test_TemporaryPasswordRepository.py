"""Repositorios da senha temporaria: o PostgreSQL (sobre SQLite) e o in-memory se comportam igual."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.pool import StaticPool

from auth_api.domain.temporary_password import (
    INVITATION_CANCELLED_REASON,
    REISSUED_REASON,
    TemporaryPassword,
    TemporaryPasswordPurpose,
)
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryCredentialRepository,
    InMemoryTemporaryPasswordRepository,
    PostgresCredentialRepository,
    PostgresTemporaryPasswordRepository,
)

NOW = datetime(2026, 10, 20, 12, 0, tzinfo=UTC)


def _postgres():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    return PostgresTemporaryPasswordRepository(factory), PostgresCredentialRepository(factory)


def _in_memory():
    credentials = InMemoryCredentialRepository()

    return InMemoryTemporaryPasswordRepository(credentials), credentials


@pytest.fixture(params=[_postgres, _in_memory], ids=["postgres", "in-memory"])
def repos(request):
    return request.param()


def _issue(key: str, issued_at: datetime = NOW, user_id: str = "user-1") -> TemporaryPassword:
    return TemporaryPassword.issue(
        temporary_password_id=f"tp-{key}",
        user_id=user_id,
        password_hash=f"hash-{key}",
        idempotency_key=key,
        issued_at=issued_at,
    )


def test_EmissaoValeVinteEQuatroHorasECriaCredencialSemSenhaDefinitiva(repos) -> None:
    repository, credentials = repos

    issued = repository.issue(_issue("k1"), before_commit=lambda: None)

    assert issued.expires_at == NOW + timedelta(hours=24)
    assert repository.find_active("user-1") == issued
    assert credentials.get_by_id("user-1") == UserCredential(user_id="user-1", password_hash=None)


def test_EmissaoNaoApagaASenhaDefinitivaExistente(repos) -> None:
    repository, credentials = repos
    credentials.save(UserCredential(user_id="user-1", password_hash="definitiva"))

    repository.issue(_issue("k1"), before_commit=lambda: None)

    assert credentials.get_by_id("user-1").password_hash == "definitiva"


def test_MesmaChaveDevolveAEmissaoOriginalSemChamarOEnvio(repos) -> None:
    repository, _ = repos
    first = repository.issue(_issue("k1"), before_commit=lambda: None)
    calls: list[str] = []

    again = repository.issue(
        _issue("k1", issued_at=NOW + timedelta(minutes=5)),
        before_commit=lambda: calls.append("envio"),
    )

    assert again == first
    assert calls == []


def test_NovaEmissaoInvalidaAAnterior(repos) -> None:
    repository, _ = repos
    repository.issue(_issue("k1"), before_commit=lambda: None)
    later = NOW + timedelta(hours=1)

    second = repository.issue(_issue("k2", issued_at=later), before_commit=lambda: None)

    assert repository.find_active("user-1") == second
    old = repository.find_by_idempotency_key("user-1", "k1")
    assert (old.invalidated_at, old.invalidation_reason) == (later, REISSUED_REASON)


def test_FalhaNoEnvioDesfazTudo(repos) -> None:
    repository, _ = repos
    repository.issue(_issue("k1"), before_commit=lambda: None)

    def falha() -> None:
        raise RuntimeError("SMTP recusou")

    with pytest.raises(RuntimeError):
        repository.issue(_issue("k2", issued_at=NOW + timedelta(hours=1)), before_commit=falha)

    # A anterior continua vigente, e a nova nao existe.
    assert repository.find_active("user-1").idempotency_key == "k1"
    assert repository.find_by_idempotency_key("user-1", "k2") is None


def test_FalhaNaPrimeiraEmissaoNaoDeixaCredencial(repos) -> None:
    repository, credentials = repos

    def falha() -> None:
        raise RuntimeError("SMTP recusou")

    with pytest.raises(RuntimeError):
        repository.issue(_issue("k1"), before_commit=falha)

    assert credentials.get_by_id("user-1") is None


def test_InvalidacaoEIdempotente(repos) -> None:
    repository, _ = repos
    repository.issue(_issue("k1"), before_commit=lambda: None)

    assert repository.invalidate_active("user-1", NOW, INVITATION_CANCELLED_REASON) == 1
    assert repository.invalidate_active("user-1", NOW, INVITATION_CANCELLED_REASON) == 0
    assert repository.find_active("user-1") is None
    assert repository.invalidate_active("sem-senha", NOW, INVITATION_CANCELLED_REASON) == 0


# Finalidade `reactivation` (SPEC-016, cenario 1.4; ADR-056, item 3) ------------------------


def test_ReativacaoApagaSoASenhaDefinitiva(repos) -> None:
    """Cenario 1.4: a definitiva sai na emissao; os perfis da credencial ficam."""
    repository, credentials = repos
    credentials.save(UserCredential("user-1", "definitiva", ("recepcao",)))
    repository.issue(_issue("convite"), before_commit=lambda: None)
    assert repository.has_definitive_password("user-1") is True

    issued = repository.issue(
        _issue("reativacao"),
        before_commit=lambda: None,
        purpose=TemporaryPasswordPurpose.REACTIVATION,
    )

    assert credentials.get_by_id("user-1") == UserCredential("user-1", None, ("recepcao",))
    assert repository.has_definitive_password("user-1") is False
    assert repository.find_active("user-1") == issued
    assert repository.find_by_idempotency_key("user-1", "convite").invalidated_at == NOW


def test_ReativacaoSemCredencialCriaACredencialSemSenha(repos) -> None:
    repository, credentials = repos
    assert repository.has_definitive_password("user-1") is False

    repository.issue(
        _issue("reativacao"),
        before_commit=lambda: None,
        purpose=TemporaryPasswordPurpose.REACTIVATION,
    )

    assert credentials.get_by_id("user-1") == UserCredential("user-1", None)


def test_FalhaNoEnvioDaReativacaoDesfazAsDuas(repos) -> None:
    """E-mail da reativacao: a definitiva e a temporaria anterior continuam como estavam."""
    repository, credentials = repos
    credentials.save(UserCredential("user-1", "definitiva"))
    repository.issue(_issue("convite"), before_commit=lambda: None)

    def falha() -> None:
        raise RuntimeError("SMTP recusou")

    with pytest.raises(RuntimeError):
        repository.issue(
            _issue("reativacao"),
            before_commit=falha,
            purpose=TemporaryPasswordPurpose.REACTIVATION,
        )

    assert credentials.get_by_id("user-1").password_hash == "definitiva"
    assert repository.find_active("user-1").idempotency_key == "convite"
    assert repository.find_by_idempotency_key("user-1", "reativacao") is None
