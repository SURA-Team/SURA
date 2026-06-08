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

    token_usado = _create_reset_token(ResetTokenId="used")
    token_usado.increment_attempt_count(attempted_at=now)
    assert token_usado.attempt_count == 1
    assert token_usado.updated_at == now
    token_usado.mark_used(used_at=now + timedelta(seconds=1))
    assert token_usado.status == PasswordResetTokenStatus.USED
    assert token_usado.used_at == now + timedelta(seconds=1)

    token_expirado = _create_reset_token(ResetTokenId="expired")
    token_expirado.mark_expired(expired_at=now + timedelta(seconds=2))
    assert token_expirado.status == PasswordResetTokenStatus.EXPIRED
    assert token_expirado.updated_at == now + timedelta(seconds=2)

    token_revogado = _create_reset_token(ResetTokenId="revoked")
    token_revogado.mark_revoked(revoked_at=now + timedelta(seconds=3), reason="manual")
    assert token_revogado.status == PasswordResetTokenStatus.REVOKED
    assert token_revogado.revoked_at == now + timedelta(seconds=3)


def test_EstadoFinalNaoEhSobrescritoPoMarkUsedExpiredOuRevoked() -> None:
    now = datetime.now(UTC)
    later = now + timedelta(seconds=60)

    token_used = _create_reset_token(ResetTokenId="used")
    token_used.mark_used(used_at=now)
    token_used.mark_expired(expired_at=later)
    assert token_used.status == PasswordResetTokenStatus.USED

    token_used2 = _create_reset_token(ResetTokenId="used2")
    token_used2.mark_used(used_at=now)
    token_used2.mark_revoked(revoked_at=later)
    assert token_used2.status == PasswordResetTokenStatus.USED

    token_expired = _create_reset_token(ResetTokenId="expired")
    token_expired.mark_expired(expired_at=now)
    token_expired.mark_used(used_at=later)
    assert token_expired.status == PasswordResetTokenStatus.EXPIRED

    token_expired2 = _create_reset_token(ResetTokenId="expired2")
    token_expired2.mark_expired(expired_at=now)
    token_expired2.mark_revoked(revoked_at=later)
    assert token_expired2.status == PasswordResetTokenStatus.EXPIRED

    token_revoked = _create_reset_token(ResetTokenId="revoked")
    token_revoked.mark_revoked(revoked_at=now)
    token_revoked.mark_used(used_at=later)
    assert token_revoked.status == PasswordResetTokenStatus.REVOKED

    token_revoked2 = _create_reset_token(ResetTokenId="revoked2")
    token_revoked2.mark_revoked(revoked_at=now)
    token_revoked2.mark_expired(expired_at=later)
    assert token_revoked2.status == PasswordResetTokenStatus.REVOKED


def test_RevokedReasonEhPreenchidoAoRevogar() -> None:
    now = datetime.now(UTC)
    token = _create_reset_token()

    token.mark_revoked(revoked_at=now, reason="nova_solicitacao")

    assert token.revoked_reason == "nova_solicitacao"


def test_RevokedReasonEhNoneParaUsedEExpired() -> None:
    now = datetime.now(UTC)
    token_used = _create_reset_token(ResetTokenId="used")
    token_expired = _create_reset_token(ResetTokenId="expired")

    token_used.mark_used(used_at=now)
    token_expired.mark_expired(expired_at=now)

    assert token_used.revoked_reason is None
    assert token_expired.revoked_reason is None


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
