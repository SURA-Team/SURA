"""Testes unitarios do caso de uso de logout."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from unittest.mock import Mock

from auth_api.application.logout_service import (
    LOGOUT_FAILED_CODE,
    LOGOUT_FAILED_MESSAGE,
    LOGOUT_SUCCESS_MESSAGE,
    LogoutService,
    hash_refresh_token,
)


class SessionStatus(str, Enum):
    """Status minimo usado pelos fakes de sessao dos testes."""

    ACTIVE = "ATIVO"
    REVOKED = "REVOGADO"


@dataclass(frozen=True, slots=True)
class FakeRefreshTokenSession:
    """Fake compativel com a entidade de dominio planejada."""

    session_id: str
    user_id: str
    refresh_token_hash: str
    status: SessionStatus
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None
    ip_address: str | None = None
    user_agent: str | None = None

    def is_valid(self, at: datetime | None = None) -> bool:
        check_time = at or datetime.now(UTC)
        return self.status == SessionStatus.ACTIVE and check_time < self.expires_at


def build_active_session() -> FakeRefreshTokenSession:
    """Cria uma sessao ativa para os cenarios de logout."""

    current_time = datetime.now(UTC)
    return FakeRefreshTokenSession(
        session_id="session-001",
        user_id="user-001",
        refresh_token_hash="token-hash",
        status=SessionStatus.ACTIVE,
        created_at=current_time,
        expires_at=current_time + timedelta(hours=1),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )


def build_logout_service(
    refresh_token_repository: Mock,
    audit_event: Mock,
    token_payload: dict[str, str] | None,
) -> LogoutService:
    """Monta o service com validacao de token mockada."""

    return LogoutService(
        refresh_token_repository=refresh_token_repository,
        audit_event=audit_event,
        refresh_token_validator=Mock(return_value=token_payload),
        refresh_token_hasher=Mock(return_value="token-hash"),
    )


def assert_standard_logout_error(response: dict[str, object]) -> None:
    """Centraliza a validacao do erro padronizado de logout."""

    assert response == {
        "success": False,
        "error": {
            "code": LOGOUT_FAILED_CODE,
            "message": LOGOUT_FAILED_MESSAGE,
            "details": {},
        },
    }


class TestLogoutServiceSuccess:
    """Agrupa o caso feliz do logout."""

    def test_logout_revokes_session_and_records_audit_event(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        session = build_active_session()
        refresh_token_repository.get_by_token_hash.return_value = session
        refresh_token_repository.revoke.return_value = True

        logout_service = build_logout_service(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            token_payload={
                "user_id": session.user_id,
                "session_id": session.session_id,
            },
        )

        response = logout_service.logout(" valid-refresh-token ")

        assert response == {
            "success": True,
            "data": {
                "message": LOGOUT_SUCCESS_MESSAGE,
            },
        }
        refresh_token_repository.get_by_token_hash.assert_called_once_with("token-hash")
        refresh_token_repository.revoke.assert_called_once()

        revoked_session_id, revoked_at = refresh_token_repository.revoke.call_args.args
        assert revoked_session_id == session.session_id
        assert revoked_at.tzinfo is UTC

        audit_event.record_logout.assert_called_once_with(
            user_id=session.user_id,
            session_id=session.session_id,
            occurred_at=revoked_at,
            metadata={
                "ip_address": session.ip_address,
                "user_agent": session.user_agent,
                "token_validation": "mock",
            },
        )


class TestLogoutServiceFailure:
    """Agrupa os cenarios de falha do logout."""

    def test_logout_rejects_blank_refresh_token_without_calling_dependencies(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        validator = Mock()
        hasher = Mock()
        logout_service = LogoutService(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            refresh_token_validator=validator,
            refresh_token_hasher=hasher,
        )

        response = logout_service.logout("   ")

        assert_standard_logout_error(response)
        validator.assert_not_called()
        hasher.assert_not_called()
        refresh_token_repository.get_by_token_hash.assert_not_called()
        refresh_token_repository.revoke.assert_not_called()
        audit_event.record_logout.assert_not_called()

    def test_logout_rejects_invalid_refresh_token_before_lookup(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        logout_service = build_logout_service(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            token_payload=None,
        )

        response = logout_service.logout("invalid-refresh-token")

        assert_standard_logout_error(response)
        refresh_token_repository.get_by_token_hash.assert_not_called()
        refresh_token_repository.revoke.assert_not_called()
        audit_event.record_logout.assert_not_called()

    def test_logout_rejects_when_session_is_not_found_by_token_hash(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        refresh_token_repository.get_by_token_hash.return_value = None
        logout_service = build_logout_service(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            token_payload={
                "user_id": "user-001",
                "session_id": "session-001",
            },
        )

        response = logout_service.logout("valid-refresh-token")

        assert_standard_logout_error(response)
        refresh_token_repository.get_by_token_hash.assert_called_once_with("token-hash")
        refresh_token_repository.revoke.assert_not_called()
        audit_event.record_logout.assert_not_called()

    def test_logout_rejects_when_session_does_not_match_token_claims(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        refresh_token_repository.get_by_token_hash.return_value = build_active_session()
        logout_service = build_logout_service(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            token_payload={
                "user_id": "another-user",
                "session_id": "session-001",
            },
        )

        response = logout_service.logout("valid-refresh-token")

        assert_standard_logout_error(response)
        refresh_token_repository.revoke.assert_not_called()
        audit_event.record_logout.assert_not_called()

    def test_logout_rejects_expired_session(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        current_time = datetime.now(UTC)
        expired_session = FakeRefreshTokenSession(
            session_id="session-001",
            user_id="user-001",
            refresh_token_hash="token-hash",
            status=SessionStatus.ACTIVE,
            created_at=current_time - timedelta(hours=2),
            expires_at=current_time - timedelta(hours=1),
        )
        refresh_token_repository.get_by_token_hash.return_value = expired_session
        logout_service = build_logout_service(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            token_payload={
                "user_id": expired_session.user_id,
                "session_id": expired_session.session_id,
            },
        )

        response = logout_service.logout("valid-refresh-token")

        assert_standard_logout_error(response)
        refresh_token_repository.revoke.assert_not_called()
        audit_event.record_logout.assert_not_called()

    def test_logout_rejects_when_repository_cannot_revoke_session(self) -> None:
        refresh_token_repository = Mock()
        audit_event = Mock()
        session = build_active_session()
        refresh_token_repository.get_by_token_hash.return_value = session
        refresh_token_repository.revoke.return_value = False
        logout_service = build_logout_service(
            refresh_token_repository=refresh_token_repository,
            audit_event=audit_event,
            token_payload={
                "user_id": session.user_id,
                "session_id": session.session_id,
            },
        )

        response = logout_service.logout("valid-refresh-token")

        assert_standard_logout_error(response)
        refresh_token_repository.revoke.assert_called_once()
        audit_event.record_logout.assert_not_called()


class TestRefreshTokenHash:
    """Protege o helper temporario de hash usado pelo logout."""

    def test_hash_refresh_token_returns_sha256_of_normalized_token(self) -> None:
        expected_hash = hashlib.sha256("refresh-token".encode("utf-8")).hexdigest()

        token_hash = hash_refresh_token("  refresh-token  ")

        assert token_hash == expected_hash
