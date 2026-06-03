from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

from auth_api.domain.password_reset_token import (
    PasswordResetToken,
    PasswordResetTokenStatus,
)


def test_CreatePasswordResetTokenDefineStatusActiveEExpiracao() -> None:
    requested_at = datetime.now(UTC)
    reset_token = _create_reset_token(RequestedAt=requested_at)

    assert reset_token.reset_token_id == "reset-001"
    assert reset_token.user_id == "user-001"
    assert reset_token.status == PasswordResetTokenStatus.ACTIVE
    assert reset_token.requested_at == requested_at
    assert reset_token.expires_at == requested_at + timedelta(seconds=1800)
    assert reset_token.attempt_count == 0
    assert not hasattr(reset_token, "session_id")


def test_IsActiveRetornaTrueSomenteParaTokenActiveENaoExpirado() -> None:
    now = datetime.now(UTC)
    reset_token = _create_reset_token(RequestedAt=now)

    assert reset_token.is_active(now + timedelta(seconds=1799)) is True
    assert reset_token.is_active(now + timedelta(seconds=1800)) is False


def test_StatusNaoAtivosNaoSaoTratadosComoAtivos() -> None:
    now = datetime.now(UTC)
    used_token = _create_reset_token(ResetTokenId="used")
    expired_token = _create_reset_token(ResetTokenId="expired")
    revoked_token = _create_reset_token(ResetTokenId="revoked")

    used_token.mark_used(used_at=now)
    expired_token.mark_expired(expired_at=now)
    revoked_token.mark_revoked(revoked_at=now)

    assert used_token.is_active(now) is False
    assert expired_token.is_active(now) is False
    assert revoked_token.is_active(now) is False


def test_MarkUsedExpiredRevokedEIncrementAttemptCountAtualizamCampos() -> None:
    now = datetime.now(UTC)
    reset_token = _create_reset_token()

    reset_token.increment_attempt_count(attempted_at=now)
    assert reset_token.attempt_count == 1
    assert reset_token.updated_at == now

    reset_token.mark_used(used_at=now + timedelta(seconds=1))
    assert reset_token.status == PasswordResetTokenStatus.USED
    assert reset_token.used_at == now + timedelta(seconds=1)

    reset_token.mark_expired(expired_at=now + timedelta(seconds=2))
    assert reset_token.status == PasswordResetTokenStatus.EXPIRED
    assert reset_token.updated_at == now + timedelta(seconds=2)

    reset_token.mark_revoked(revoked_at=now + timedelta(seconds=3))
    assert reset_token.status == PasswordResetTokenStatus.REVOKED
    assert reset_token.revoked_at == now + timedelta(seconds=3)


def test_ReprEStrNaoExpoemTokenHashOuTokenBruto() -> None:
    raw_token = "reset-token-bruto-sensivel"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    reset_token = _create_reset_token(TokenHash=token_hash)

    assert raw_token not in repr(reset_token)
    assert raw_token not in str(reset_token)
    assert token_hash not in repr(reset_token)
    assert token_hash not in str(reset_token)


def _create_reset_token(
    *,
    ResetTokenId: str = "reset-001",
    TokenHash: str = "hash-seguro",
    RequestedAt: datetime | None = None,
    TtlSeconds: int = 1800,
) -> PasswordResetToken:
    return PasswordResetToken.create(
        reset_token_id=ResetTokenId,
        user_id="user-001",
        token_hash=TokenHash,
        requested_at=RequestedAt or datetime.now(UTC),
        reset_token_ttl_seconds=TtlSeconds,
    )
