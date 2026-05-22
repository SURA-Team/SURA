from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from auth_api.domain.session import Session, SessionStatus
from auth_api.settings import (
    DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS,
    DEFAULT_SESSION_TTL_SECONDS,
)


def test_CreateSessionAtivaComDuracaoDeUmaHora() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    assert session.status == SessionStatus.ACTIVE
    assert session.is_active(started_at) is True
    assert session.expires_at == started_at + timedelta(seconds=DEFAULT_SESSION_TTL_SECONDS)


def test_CreateSessionCalculaExpiresAtComSessionTtlSeconds() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
        session_ttl_seconds=120,
    )

    assert session.expires_at == started_at + timedelta(seconds=120)


def test_CreateSessionCalculaActivityConfirmationRequiredAt() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    assert session.activity_confirmation_required_at == started_at + timedelta(
        seconds=DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS
    )


def test_SessionNaoExigeConfirmacaoAntesDeQuarentaECincoMinutos() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    assert (
        session.requires_activity_confirmation(
            started_at + timedelta(seconds=DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS - 1)
        )
        is False
    )


def test_SessionExigeConfirmacaoEntreQuarentaECincoESessentaMinutos() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    assert (
        session.requires_activity_confirmation(
            started_at + timedelta(seconds=DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS)
        )
        is True
    )
    assert session.requires_activity_confirmation(started_at + timedelta(minutes=59, seconds=59)) is True


def test_SessionExpiradaEIdentificadaCorretamente() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    assert session.is_expired(started_at + timedelta(seconds=DEFAULT_SESSION_TTL_SECONDS - 1)) is False
    assert session.is_expired(started_at + timedelta(seconds=DEFAULT_SESSION_TTL_SECONDS)) is True
    assert session.is_active(started_at + timedelta(seconds=DEFAULT_SESSION_TTL_SECONDS)) is False


def test_ConfirmActivityEstendeSessaoPorUmaHoraAPartirDaConfirmacao() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    confirmed_at = started_at + timedelta(minutes=50)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    session.confirm_activity(confirmed_at=confirmed_at)

    assert session.expires_at == confirmed_at + timedelta(seconds=DEFAULT_SESSION_TTL_SECONDS)
    assert session.activity_confirmation_required_at == confirmed_at + timedelta(
        seconds=DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS
    )
    assert session.confirmed_at == confirmed_at
    assert session.last_activity_at == confirmed_at


def test_ConfirmActivityNaoAlteraNemDependeDeRefreshToken() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    confirmed_at = started_at + timedelta(minutes=50)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    session.confirm_activity(confirmed_at=confirmed_at)

    assert not hasattr(session, "refresh_token")
    assert not hasattr(session, "refresh_token_id")


def test_ConfirmActivityFalhaQuandoSessaoExpirou() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    with pytest.raises(ValueError):
        session.confirm_activity(confirmed_at=started_at + timedelta(hours=1))


def test_RevokeSessionAlteraStatusCorretamente() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    revoked_at = started_at + timedelta(minutes=10)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    session.revoke(at=revoked_at, reason="logout_forcado")

    assert session.status == SessionStatus.REVOKED
    assert session.ended_at == revoked_at
    assert session.end_reason == "logout_forcado"
    assert session.is_active(revoked_at) is False


def test_MarkCompromisedSessionAlteraStatusCorretamente() -> None:
    started_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    compromised_at = started_at + timedelta(minutes=10)
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=started_at,
    )

    session.mark_compromised(at=compromised_at, reason="refresh_reuse")

    assert session.status == SessionStatus.COMPROMISED
    assert session.ended_at == compromised_at
    assert session.end_reason == "refresh_reuse"
    assert session.is_active(compromised_at) is False
