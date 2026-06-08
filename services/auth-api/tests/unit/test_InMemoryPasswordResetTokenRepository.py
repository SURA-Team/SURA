from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

from auth_api.domain.password_reset_token import (
    PasswordResetToken,
    PasswordResetTokenStatus,
)
from auth_api.infrastructure.repositories import InMemoryPasswordResetTokenRepository


def CriarHash(Valor: str) -> str:
    return hashlib.sha256(Valor.encode("utf-8")).hexdigest()


def CriarPasswordResetToken(
    *,
    ResetTokenId: str = "reset-001",
    UserId: str = "user-001",
    TokenHash: str | None = None,
    RequestedAt: datetime | None = None,
    TtlSeconds: int = 1800,
) -> PasswordResetToken:
    return PasswordResetToken.create(
        reset_token_id=ResetTokenId,
        user_id=UserId,
        token_hash=TokenHash or CriarHash(f"valor-simulado-{ResetTokenId}"),
        requested_at=RequestedAt or datetime.now(UTC),
        reset_token_ttl_seconds=TtlSeconds,
    )


def test_SaveEFindByHashRetornaPasswordResetToken() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    reset_token = CriarPasswordResetToken()

    repositorio.save(reset_token)

    token_salvo = repositorio.find_by_hash(reset_token.token_hash)

    assert token_salvo is not None
    assert token_salvo.reset_token_id == reset_token.reset_token_id
    assert token_salvo.token_hash == reset_token.token_hash
    assert not hasattr(token_salvo, "session_id")


def test_FindByHashRetornaNoneParaHashInexistente() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()

    assert repositorio.find_by_hash("hash-inexistente") is None


def test_FindActiveByHashRetornaSomenteTokenAtivo() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    reset_token = CriarPasswordResetToken()
    repositorio.save(reset_token)

    token_ativo = repositorio.find_active_by_hash(reset_token.token_hash)

    assert token_ativo is not None
    assert token_ativo.status == PasswordResetTokenStatus.ACTIVE


def test_FindActiveByHashNaoRetornaTokenExpiradoUsadoOuRevogado() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    expired_token = CriarPasswordResetToken(
        ResetTokenId="expired",
        RequestedAt=now - timedelta(seconds=10),
        TtlSeconds=1,
    )
    used_token = CriarPasswordResetToken(ResetTokenId="used")
    revoked_token = CriarPasswordResetToken(ResetTokenId="revoked")
    used_token.mark_used(used_at=now)
    revoked_token.mark_revoked(revoked_at=now)

    repositorio.save(expired_token)
    repositorio.save(used_token)
    repositorio.save(revoked_token)

    assert repositorio.find_active_by_hash(expired_token.token_hash) is None
    assert repositorio.find_active_by_hash(used_token.token_hash) is None
    assert repositorio.find_active_by_hash(revoked_token.token_hash) is None


def test_FindActiveByUserListaSomenteTokensAtivosDoUsuario() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    active_token = CriarPasswordResetToken(ResetTokenId="active")
    other_user_token = CriarPasswordResetToken(ResetTokenId="other-user", UserId="user-002")
    revoked_token = CriarPasswordResetToken(ResetTokenId="revoked")
    revoked_token.mark_revoked(revoked_at=datetime.now(UTC))
    repositorio.save(active_token)
    repositorio.save(other_user_token)
    repositorio.save(revoked_token)

    tokens_ativos = repositorio.find_active_by_user("user-001")

    assert [token.reset_token_id for token in tokens_ativos] == ["active"]


def test_MarkUsedExpiredRevokedEIncrementAttemptCountAtualizamStatus() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)

    token_used = CriarPasswordResetToken(ResetTokenId="used")
    repositorio.save(token_used)
    assert repositorio.increment_attempt_count("used", now) is True
    assert repositorio.mark_used("used", now + timedelta(seconds=1)) is True
    token_usado = repositorio.find_by_hash(token_used.token_hash)
    assert token_usado is not None
    assert token_usado.attempt_count == 1
    assert token_usado.status == PasswordResetTokenStatus.USED
    assert token_usado.used_at == now + timedelta(seconds=1)

    token_exp = CriarPasswordResetToken(ResetTokenId="expired")
    repositorio.save(token_exp)
    assert repositorio.mark_expired("expired", now + timedelta(seconds=2)) is True
    token_expirado = repositorio.find_by_hash(token_exp.token_hash)
    assert token_expirado is not None
    assert token_expirado.status == PasswordResetTokenStatus.EXPIRED

    token_rev = CriarPasswordResetToken(ResetTokenId="revoked")
    repositorio.save(token_rev)
    assert repositorio.mark_revoked("revoked", now + timedelta(seconds=3), "manual") is True
    token_revogado = repositorio.find_by_hash(token_rev.token_hash)
    assert token_revogado is not None
    assert token_revogado.status == PasswordResetTokenStatus.REVOKED
    assert token_revogado.revoked_at == now + timedelta(seconds=3)


def test_EstadoFinalNaoEhSobrescrito() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    later = now + timedelta(seconds=60)

    token_used = CriarPasswordResetToken(ResetTokenId="used")
    repositorio.save(token_used)
    repositorio.mark_used("used", now)
    assert repositorio.mark_expired("used", later) is False
    assert repositorio.mark_revoked("used", later, "motivo") is False
    assert repositorio.find_by_hash(token_used.token_hash).status == PasswordResetTokenStatus.USED

    token_exp = CriarPasswordResetToken(ResetTokenId="exp")
    repositorio.save(token_exp)
    repositorio.mark_expired("exp", now)
    assert repositorio.mark_used("exp", later) is False
    assert repositorio.mark_revoked("exp", later, "motivo") is False
    assert repositorio.find_by_hash(token_exp.token_hash).status == PasswordResetTokenStatus.EXPIRED

    token_rev = CriarPasswordResetToken(ResetTokenId="rev")
    repositorio.save(token_rev)
    repositorio.mark_revoked("rev", now, "motivo")
    assert repositorio.mark_used("rev", later) is False
    assert repositorio.mark_expired("rev", later) is False
    assert repositorio.find_by_hash(token_rev.token_hash).status == PasswordResetTokenStatus.REVOKED


def test_ConsumeActiveByHashConsomeTokenAtivo() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    token = CriarPasswordResetToken()
    repositorio.save(token)

    consumido = repositorio.consume_active_by_hash(token.token_hash, now)

    assert consumido is not None
    assert consumido.status == PasswordResetTokenStatus.USED
    assert consumido.used_at == now
    assert repositorio.find_by_hash(token.token_hash).status == PasswordResetTokenStatus.USED


def test_ConsumeActiveByHashSegundaChamadaRetornaNone() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    token = CriarPasswordResetToken()
    repositorio.save(token)

    primeiro = repositorio.consume_active_by_hash(token.token_hash, now)
    segundo = repositorio.consume_active_by_hash(token.token_hash, now)

    assert primeiro is not None
    assert segundo is None


def test_ConsumeActiveByHashTokenExpiradoRetornaNone() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    token = CriarPasswordResetToken(
        RequestedAt=now - timedelta(seconds=10),
        TtlSeconds=1,
    )
    repositorio.save(token)

    assert repositorio.consume_active_by_hash(token.token_hash, now) is None


def test_ConsumeActiveByHashTokenUsadoOuRevogadoRetornaNone() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    token_used = CriarPasswordResetToken(ResetTokenId="used")
    token_rev = CriarPasswordResetToken(ResetTokenId="rev")
    repositorio.save(token_used)
    repositorio.save(token_rev)
    repositorio.mark_used("used", now)
    repositorio.mark_revoked("rev", now, "motivo")

    assert repositorio.consume_active_by_hash(token_used.token_hash, now) is None
    assert repositorio.consume_active_by_hash(token_rev.token_hash, now) is None


def test_RevokeActiveByUserPreencheRevokedReason() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    token = CriarPasswordResetToken()
    repositorio.save(token)

    repositorio.revoke_active_by_user("user-001", now, "nova_solicitacao")

    token_revogado = repositorio.find_by_hash(token.token_hash)
    assert token_revogado is not None
    assert token_revogado.revoked_reason == "nova_solicitacao"


def test_RevokeActiveByUserNaoAlteraTokensFinais() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)
    token_used = CriarPasswordResetToken(ResetTokenId="used")
    repositorio.save(token_used)
    repositorio.mark_used("used", now - timedelta(seconds=1))

    total = repositorio.revoke_active_by_user("user-001", now, "nova_solicitacao")

    assert total == 0
    assert repositorio.find_by_hash(token_used.token_hash).status == PasswordResetTokenStatus.USED


def test_RevokeActiveByUserRevogaSomenteTokensAtivosDoUsuario() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    revoked_at = datetime.now(UTC)
    token_um = CriarPasswordResetToken(ResetTokenId="reset-001")
    token_dois = CriarPasswordResetToken(ResetTokenId="reset-002")
    token_outro_usuario = CriarPasswordResetToken(ResetTokenId="reset-003", UserId="user-002")
    token_ja_revogado = CriarPasswordResetToken(ResetTokenId="reset-004")
    token_ja_revogado.mark_revoked(revoked_at=revoked_at - timedelta(minutes=1))
    repositorio.save(token_um)
    repositorio.save(token_dois)
    repositorio.save(token_outro_usuario)
    repositorio.save(token_ja_revogado)

    total_revogado = repositorio.revoke_active_by_user("user-001", revoked_at, "new_reset")

    assert total_revogado == 2
    assert repositorio.find_by_hash(token_um.token_hash).status == PasswordResetTokenStatus.REVOKED
    assert repositorio.find_by_hash(token_dois.token_hash).status == PasswordResetTokenStatus.REVOKED
    assert (
        repositorio.find_by_hash(token_outro_usuario.token_hash).status
        == PasswordResetTokenStatus.ACTIVE
    )
    assert repositorio.find_by_hash(token_ja_revogado.token_hash).revoked_at == (
        revoked_at - timedelta(minutes=1)
    )


def test_RepositorioNaoSalvaTokenBrutoNoReprOuStr() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    valor_bruto_simulado = "reset-token-bruto"
    token_hash = CriarHash(valor_bruto_simulado)
    reset_token = CriarPasswordResetToken(TokenHash=token_hash)

    repositorio.save(reset_token)

    token_salvo = repositorio.find_by_hash(token_hash)

    assert token_salvo is not None
    assert valor_bruto_simulado not in repr(token_salvo)
    assert valor_bruto_simulado not in str(token_salvo)
    assert token_hash not in repr(token_salvo)
    assert token_hash not in str(token_salvo)


def test_OperacoesRetornamFalseOuVazioParaTokenInexistente() -> None:
    repositorio = InMemoryPasswordResetTokenRepository()
    now = datetime.now(UTC)

    assert repositorio.find_active_by_user("missing") == []
    assert repositorio.mark_used("missing", now) is False
    assert repositorio.mark_expired("missing", now) is False
    assert repositorio.mark_revoked("missing", now, "motivo") is False
    assert repositorio.increment_attempt_count("missing", now) is False
    assert repositorio.revoke_active_by_user("missing", now, "motivo") == 0
