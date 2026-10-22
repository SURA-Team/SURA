"""Unidade da troca de senha no primeiro acesso (TASK-AUTH-039).

O PostgreSQL (sobre SQLite) e o in-memory se comportam igual; a falha no meio da
confirmacao e simulada no PostgreSQL, que desfaz a transacao de verdade.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.pool import StaticPool

from auth_api.application.ports.password_change_unit import (
    PasswordChange,
)
from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.temporary_password import (
    PASSWORD_CHANGED_REASON,
    TemporaryPassword,
)
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryCredentialRepository,
    InMemoryPasswordChangeUnit,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    PostgresCredentialRepository,
    PostgresPasswordChangeUnit,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresTemporaryPasswordRepository,
)

NOW = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)
USER_ID = "user-1"
CHANGE = PasswordChange(
    user_id=USER_ID,
    session_id="s-atual",
    temporary_password_id="tp-1",
    new_password_hash="hash-nova",
)


@dataclass
class Harness:
    unit: Any
    credentials: Any
    temporary_passwords: Any
    sessions: Any
    refresh_tokens: Any


def _postgres() -> Harness:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    return Harness(
        PostgresPasswordChangeUnit(factory, clock=lambda: NOW),
        PostgresCredentialRepository(factory),
        PostgresTemporaryPasswordRepository(factory),
        PostgresSessionRepository(factory),
        PostgresRefreshTokenRepository(factory),
    )


def _in_memory() -> Harness:
    credentials = InMemoryCredentialRepository()
    temporary_passwords = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()

    return Harness(
        InMemoryPasswordChangeUnit(
            temporary_passwords, sessions, refresh_tokens, clock=lambda: NOW
        ),
        credentials,
        temporary_passwords,
        sessions,
        refresh_tokens,
    )


def _prepare(harness: Harness) -> Harness:
    """Convidado sem senha definitiva, com a sessao atual, outra restrita, uma restrita
    vencida (que ainda renovaria) e uma comum, cada uma com um refresh token."""

    harness.temporary_passwords.issue(_temporary_password("tp-1", "convite-1"), lambda: None)

    for session_id, restricted, expired in (
        ("s-atual", True, False),
        ("s-outra", True, False),
        ("s-vencida", True, True),
        ("s-comum", False, False),
    ):
        session = Session.create(
            session_id=session_id,
            user_id=USER_ID,
            started_at=NOW,
            password_change_required=restricted,
        )
        if expired:
            session.mark_expired(NOW)
        harness.sessions.save(session)
        harness.refresh_tokens.save(
            RefreshToken.create(
                refresh_token_id=f"rt-{session_id}",
                user_id=USER_ID,
                session_id=session_id,
                token_hash=f"hash-{session_id}",
                issued_at=NOW,
            )
        )

    return harness


@pytest.fixture(params=[_postgres, _in_memory], ids=["postgres", "in-memory"])
def harness(request) -> Harness:
    return _prepare(request.param())


def _temporary_password(temporary_password_id: str, key: str) -> TemporaryPassword:
    return TemporaryPassword.issue(
        temporary_password_id=temporary_password_id,
        user_id=USER_ID,
        password_hash=f"hash-{key}",
        idempotency_key=key,
        issued_at=NOW,
    )


def _token_status(harness: Harness, session_id: str) -> RefreshTokenStatus:
    return harness.refresh_tokens.find_by_hash(f"hash-{session_id}").status


def _assert_nothing_changed(harness: Harness) -> None:
    assert harness.credentials.get_by_id(USER_ID).password_hash is None
    assert harness.temporary_passwords.find_active(USER_ID).temporary_password_id == "tp-1"
    assert harness.sessions.get_by_id("s-atual").password_change_required is True
    assert harness.sessions.get_by_id("s-outra").status == SessionStatus.ACTIVE
    for session_id in ("s-atual", "s-outra", "s-vencida", "s-comum"):
        assert _token_status(harness, session_id) == RefreshTokenStatus.ACTIVE


def test_TrocaGravaASenhaDefinitivaDoConvidadoSemSenha(harness: Harness) -> None:
    assert harness.credentials.get_by_id(USER_ID).password_hash is None

    outcome = harness.unit.complete(CHANGE)

    assert outcome.completed is True
    assert harness.credentials.get_by_id(USER_ID).password_hash == "hash-nova"


def test_TrocaInvalidaASenhaTemporariaETiraARestricaoDaSessaoAtual(harness: Harness) -> None:
    harness.unit.complete(CHANGE)

    assert harness.temporary_passwords.find_active(USER_ID) is None
    issued = harness.temporary_passwords.find_by_idempotency_key(USER_ID, "convite-1")
    assert (issued.invalidated_at, issued.invalidation_reason) == (NOW, PASSWORD_CHANGED_REASON)
    current = harness.sessions.get_by_id("s-atual")
    assert (current.status, current.password_change_required) == (SessionStatus.ACTIVE, False)
    assert _token_status(harness, "s-atual") == RefreshTokenStatus.ACTIVE


def test_TrocaRevogaAsOutrasSessoesRestritasEOsRefreshTokensDelas(harness: Harness) -> None:
    outcome = harness.unit.complete(CHANGE)

    other = harness.sessions.get_by_id("s-outra")
    assert (other.status, other.end_reason) == (SessionStatus.REVOKED, PASSWORD_CHANGED_REASON)
    # A vencida continua vencida, mas o refresh token dela nao cria mais a sucessora.
    assert harness.sessions.get_by_id("s-vencida").status == SessionStatus.EXPIRED
    assert _token_status(harness, "s-outra") == RefreshTokenStatus.REVOKED
    assert _token_status(harness, "s-vencida") == RefreshTokenStatus.REVOKED
    # A sessao comum nao foi aberta com a senha temporaria.
    assert harness.sessions.get_by_id("s-comum").status == SessionStatus.ACTIVE
    assert _token_status(harness, "s-comum") == RefreshTokenStatus.ACTIVE
    assert (outcome.sessions_revoked, outcome.refresh_tokens_revoked) == (1, 2)


def test_SenhaTemporariaReemitidaAntesDaConfirmacaoNaoMudaNada(harness: Harness) -> None:
    harness.temporary_passwords.issue(_temporary_password("tp-2", "convite-2"), lambda: None)

    outcome = harness.unit.complete(CHANGE)

    assert outcome.completed is False
    assert harness.credentials.get_by_id(USER_ID).password_hash is None
    assert harness.temporary_passwords.find_active(USER_ID).temporary_password_id == "tp-2"
    assert harness.sessions.get_by_id("s-outra").status == SessionStatus.ACTIVE


def test_SessaoEncerradaAntesDaConfirmacaoNaoMudaNada(harness: Harness) -> None:
    harness.sessions.revoke("s-atual", "logout")

    outcome = harness.unit.complete(CHANGE)

    assert outcome.completed is False
    assert harness.credentials.get_by_id(USER_ID).password_hash is None
    assert harness.temporary_passwords.find_active(USER_ID).temporary_password_id == "tp-1"


def test_FalhaNoMeioDaConfirmacaoNaoMudaNada(monkeypatch) -> None:
    # Criterio 13: a senha ja foi gravada e a temporaria invalidada quando a revogacao falha.
    harness = _prepare(_postgres())

    def falha(*args, **kwargs):
        raise RuntimeError("banco caiu no meio da confirmacao")

    monkeypatch.setattr(PostgresPasswordChangeUnit, "_revoke_other_sessions", falha)

    with pytest.raises(RuntimeError):
        harness.unit.complete(CHANGE)

    _assert_nothing_changed(harness)


# --------------------------------------------------------------------------------------
# Troca na sessao comum (TASK-AUTH-032): a atual e `s-comum`, e a senha definitiva existe
# --------------------------------------------------------------------------------------

COMMON_CHANGE = PasswordChange(
    user_id=USER_ID,
    session_id="s-comum",
    new_password_hash="hash-nova",
    current_password_hash="hash-definitiva",
)


def _with_definitive_password(harness: Harness) -> Harness:
    harness.credentials.save(UserCredential(USER_ID, "hash-definitiva"))
    return harness


def test_TrocaComumGravaASenhaERevogaTodasAsOutrasSessoes(harness: Harness) -> None:
    _with_definitive_password(harness)

    outcome = harness.unit.complete(COMMON_CHANGE)

    assert outcome.completed is True
    assert harness.credentials.get_by_id(USER_ID).password_hash == "hash-nova"
    # A sessao atual continua ativa, com o seu refresh token.
    assert harness.sessions.get_by_id("s-comum").status == SessionStatus.ACTIVE
    assert _token_status(harness, "s-comum") == RefreshTokenStatus.ACTIVE
    # As demais caem, restritas ou nao; a vencida perde o refresh token.
    for session_id in ("s-atual", "s-outra"):
        session = harness.sessions.get_by_id(session_id)
        assert (session.status, session.end_reason) == (
            SessionStatus.REVOKED,
            PASSWORD_CHANGED_REASON,
        )
    assert harness.sessions.get_by_id("s-vencida").status == SessionStatus.EXPIRED
    for session_id in ("s-atual", "s-outra", "s-vencida"):
        assert _token_status(harness, session_id) == RefreshTokenStatus.REVOKED
    assert (outcome.sessions_revoked, outcome.refresh_tokens_revoked) == (2, 3)


def test_TrocaComumComASenhaJaTrocadaNoMeioNaoMudaNada(harness: Harness) -> None:
    # Outra requisicao trocou a senha depois que esta conferiu a senha atual.
    harness.credentials.save(UserCredential(USER_ID, "hash-de-outra-troca"))

    outcome = harness.unit.complete(COMMON_CHANGE)

    assert outcome.completed is False
    assert harness.credentials.get_by_id(USER_ID).password_hash == "hash-de-outra-troca"
    assert harness.sessions.get_by_id("s-outra").status == SessionStatus.ACTIVE


def test_TrocaComumNumaSessaoRestritaNaoMudaNada(harness: Harness) -> None:
    _with_definitive_password(harness)

    outcome = harness.unit.complete(
        PasswordChange(
            user_id=USER_ID,
            session_id="s-atual",
            new_password_hash="hash-nova",
            current_password_hash="hash-definitiva",
        )
    )

    assert outcome.completed is False
    assert harness.credentials.get_by_id(USER_ID).password_hash == "hash-definitiva"


def test_FalhaNoMeioDaTrocaComumNaoMudaNada(monkeypatch) -> None:
    # Criterio 8 da TASK-AUTH-032: a senha nova ja foi gravada quando a revogacao falha.
    harness = _with_definitive_password(_prepare(_postgres()))

    def falha(*args, **kwargs):
        raise RuntimeError("banco caiu no meio da confirmacao")

    monkeypatch.setattr(PostgresPasswordChangeUnit, "_revoke_other_sessions", falha)

    with pytest.raises(RuntimeError):
        harness.unit.complete(COMMON_CHANGE)

    assert harness.credentials.get_by_id(USER_ID).password_hash == "hash-definitiva"
    for session_id in ("s-atual", "s-outra", "s-comum"):
        assert harness.sessions.get_by_id(session_id).status == SessionStatus.ACTIVE
    for session_id in ("s-atual", "s-outra", "s-vencida", "s-comum"):
        assert _token_status(harness, session_id) == RefreshTokenStatus.ACTIVE
