from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.settings import DEFAULT_REFRESH_TOKEN_TTL_SECONDS


def test_CreateRefreshTokenArmazenaHashSemTokenBruto() -> None:
    issued_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    raw_token = "refresh-token-bruto-que-nao-deve-ser-salvo"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash=token_hash,
        issued_at=issued_at,
    )

    assert refresh_token.token_hash == token_hash
    assert refresh_token.expires_at == issued_at + timedelta(seconds=DEFAULT_REFRESH_TOKEN_TTL_SECONDS)
    assert raw_token not in repr(refresh_token)
    assert token_hash not in repr(refresh_token)
    assert token_hash not in str(refresh_token)


def test_RefreshTokenAtivoEIdentificadoCorretamente() -> None:
    issued_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="hash-do-token",
        issued_at=issued_at,
    )

    assert refresh_token.status == RefreshTokenStatus.ACTIVE
    assert refresh_token.is_active(issued_at) is True
    assert refresh_token.is_expired(issued_at) is False


def test_RefreshTokenExpiradoEIdentificadoCorretamente() -> None:
    issued_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="hash-do-token",
        issued_at=issued_at,
    )

    assert refresh_token.is_expired(issued_at + timedelta(seconds=DEFAULT_REFRESH_TOKEN_TTL_SECONDS - 1)) is False
    assert refresh_token.is_expired(issued_at + timedelta(seconds=DEFAULT_REFRESH_TOKEN_TTL_SECONDS)) is True
    assert refresh_token.is_active(issued_at + timedelta(seconds=DEFAULT_REFRESH_TOKEN_TTL_SECONDS)) is False


def test_MarkRotatedDefineStatusEReplacedByTokenId() -> None:
    issued_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    rotated_at = issued_at + timedelta(minutes=10)
    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="hash-do-token",
        issued_at=issued_at,
    )

    refresh_token.mark_rotated(
        replaced_by_token_id="rt-002",
        rotated_at=rotated_at,
    )

    assert refresh_token.status == RefreshTokenStatus.ROTATED
    assert refresh_token.replaced_by_token_id == "rt-002"
    assert refresh_token.updated_at == rotated_at
    assert refresh_token.is_active(rotated_at) is False


def test_MarkRevokedDefineStatusERevokedAt() -> None:
    issued_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    revoked_at = issued_at + timedelta(minutes=10)
    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="hash-do-token",
        issued_at=issued_at,
    )

    refresh_token.mark_revoked(revoked_at=revoked_at)

    assert refresh_token.status == RefreshTokenStatus.REVOKED
    assert refresh_token.revoked_at == revoked_at
    assert refresh_token.updated_at == revoked_at
    assert refresh_token.is_active(revoked_at) is False


def test_MarkReusedDefineStatusEReuseDetectedAt() -> None:
    issued_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
    reused_at = issued_at + timedelta(minutes=10)
    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="hash-do-token",
        issued_at=issued_at,
    )

    refresh_token.mark_reused(reused_at=reused_at)

    assert refresh_token.status == RefreshTokenStatus.REUSED
    assert refresh_token.reuse_detected_at == reused_at
    assert refresh_token.updated_at == reused_at
    assert refresh_token.is_active(reused_at) is False


def test_TokenBrutoNaoApareceNaRepresentacaoTextual() -> None:
    raw_token = "refresh-token-bruto-sensivel"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash=token_hash,
    )

    assert raw_token not in repr(refresh_token)
    assert raw_token not in str(refresh_token)
    assert token_hash not in repr(refresh_token)
    assert token_hash not in str(refresh_token)
