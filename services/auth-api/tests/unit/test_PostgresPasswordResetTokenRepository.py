from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.pool import StaticPool

from auth_api.domain.password_reset_token import (
    PasswordResetToken,
    PasswordResetTokenStatus,
)
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.database.models import PasswordResetTokenModel
from auth_api.infrastructure.repositories import (
    PostgresPasswordResetTokenRepository,
    PostgresUserRepository,
)


def test_ModelRepresentaCamposEsperadosESemSessionId() -> None:
    reset_token = _create_reset_token()
    model = PasswordResetTokenModel.create(reset_token)

    assert model.reset_token_id == "reset-001"
    assert model.user_id == "user-001"
    assert model.token_hash == "hash-seguro"
    assert model.status == PasswordResetTokenStatus.ACTIVE.value
    assert model.requested_at == reset_token.requested_at
    assert model.expires_at == reset_token.expires_at
    assert model.used_at is None
    assert model.revoked_at is None
    assert model.revoked_reason is None
    assert model.attempt_count == 0
    assert not hasattr(model, "session_id")
    assert "hash-seguro" not in repr(model)


def test_ModelConverteDomainParaModelEDepoisParaDomain() -> None:
    reset_token = _create_reset_token()
    reset_token.increment_attempt_count(attempted_at=reset_token.requested_at)
    model = PasswordResetTokenModel.create(reset_token)

    domain = model.to_domain()

    assert domain.reset_token_id == reset_token.reset_token_id
    assert domain.user_id == reset_token.user_id
    assert domain.token_hash == reset_token.token_hash
    assert domain.status == reset_token.status
    assert domain.requested_at == reset_token.requested_at
    assert domain.expires_at == reset_token.expires_at
    assert domain.attempt_count == 1
    assert not hasattr(domain, "session_id")


def test_SaveFindByHashSemExporHashNoRepr() -> None:
    repository = _build_repository()
    reset_token = _create_reset_token()

    repository.save(reset_token)
    persisted_reset_token = repository.find_by_hash("hash-seguro")

    assert persisted_reset_token is not None
    assert persisted_reset_token.reset_token_id == "reset-001"
    assert persisted_reset_token.user_id == "user-001"
    assert persisted_reset_token.status == PasswordResetTokenStatus.ACTIVE
    assert "hash-seguro" not in repr(persisted_reset_token)
    assert "hash-seguro" not in str(persisted_reset_token)
    assert not hasattr(persisted_reset_token, "session_id")


def test_FindActiveByHashRetornaSomenteTokenAtivoENaoExpirado() -> None:
    repository = _build_repository()
    active_reset_token = _create_reset_token(
        ResetTokenId="reset-active",
        TokenHash="hash-active",
    )
    expired_reset_token = _create_reset_token(
        ResetTokenId="reset-expired",
        TokenHash="hash-expired",
        RequestedAt=datetime.now(UTC) - timedelta(hours=1),
    )

    repository.save(active_reset_token)
    repository.save(expired_reset_token)

    assert repository.find_active_by_hash("hash-active") is not None
    assert repository.find_active_by_hash("hash-expired") is None
    assert repository.find_active_by_hash("missing") is None


def test_FindActiveByHashNaoRetornaTokenUsadoExpiradoOuRevogado() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_reset_token(ResetTokenId="used", TokenHash="hash-used"))
    repository.save(_create_reset_token(ResetTokenId="expired", TokenHash="hash-expired"))
    repository.save(_create_reset_token(ResetTokenId="revoked", TokenHash="hash-revoked"))

    repository.mark_used("used", now)
    repository.mark_expired("expired", now)
    repository.mark_revoked("revoked", now, "manual")

    assert repository.find_active_by_hash("hash-used") is None
    assert repository.find_active_by_hash("hash-expired") is None
    assert repository.find_active_by_hash("hash-revoked") is None


def test_FindActiveByUserListaSomenteTokensAtivosDoUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    active_reset_token = _create_reset_token(
        ResetTokenId="active",
        TokenHash="hash-active",
    )
    other_user_reset_token = _create_reset_token(
        ResetTokenId="other-user",
        UserId="user-002",
        TokenHash="hash-other",
    )
    revoked_reset_token = _create_reset_token(
        ResetTokenId="revoked",
        TokenHash="hash-revoked",
    )

    repository.save(active_reset_token)
    repository.save(other_user_reset_token)
    repository.save(revoked_reset_token)
    repository.mark_revoked("revoked", now, "manual")

    active_tokens = repository.find_active_by_user("user-001")

    assert [token.reset_token_id for token in active_tokens] == ["active"]


def test_MarkUsedExpiredRevokedEIncrementAttemptCountAtualizamStatus() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_reset_token(ResetTokenId="used", TokenHash="hash-used"))
    assert repository.increment_attempt_count("used", now) is True
    assert repository.mark_used("used", now + timedelta(seconds=1)) is True
    used_token = repository.find_by_hash("hash-used")
    assert used_token is not None
    assert used_token.attempt_count == 1
    assert used_token.status == PasswordResetTokenStatus.USED
    assert used_token.used_at == now + timedelta(seconds=1)

    repository.save(_create_reset_token(ResetTokenId="expired", TokenHash="hash-expired"))
    assert repository.mark_expired("expired", now + timedelta(seconds=2)) is True
    expired_token = repository.find_by_hash("hash-expired")
    assert expired_token is not None
    assert expired_token.status == PasswordResetTokenStatus.EXPIRED

    repository.save(_create_reset_token(ResetTokenId="revoked", TokenHash="hash-revoked"))
    assert repository.mark_revoked("revoked", now + timedelta(seconds=3), "manual") is True
    revoked_token = repository.find_by_hash("hash-revoked")
    assert revoked_token is not None
    assert revoked_token.status == PasswordResetTokenStatus.REVOKED
    assert revoked_token.revoked_at == now + timedelta(seconds=3)


def test_EstadoFinalNaoEhSobrescrito() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    later = now + timedelta(seconds=60)

    repository.save(_create_reset_token(ResetTokenId="used", TokenHash="hash-used"))
    repository.mark_used("used", now)
    assert repository.mark_expired("used", later) is False
    assert repository.mark_revoked("used", later, "motivo") is False
    assert repository.find_by_hash("hash-used").status == PasswordResetTokenStatus.USED

    repository.save(_create_reset_token(ResetTokenId="exp", TokenHash="hash-exp"))
    repository.mark_expired("exp", now)
    assert repository.mark_used("exp", later) is False
    assert repository.mark_revoked("exp", later, "motivo") is False
    assert repository.find_by_hash("hash-exp").status == PasswordResetTokenStatus.EXPIRED

    repository.save(_create_reset_token(ResetTokenId="rev", TokenHash="hash-rev"))
    repository.mark_revoked("rev", now, "motivo")
    assert repository.mark_used("rev", later) is False
    assert repository.mark_expired("rev", later) is False
    assert repository.find_by_hash("hash-rev").status == PasswordResetTokenStatus.REVOKED


def test_ConsumeActiveByHashConsomeTokenAtivo() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_reset_token())

    consumido = repository.consume_active_by_hash("hash-seguro", now)

    assert consumido is not None
    assert consumido.status == PasswordResetTokenStatus.USED
    assert consumido.used_at == now
    assert repository.find_by_hash("hash-seguro").status == PasswordResetTokenStatus.USED


def test_ConsumeActiveByHashSegundaChamadaRetornaNone() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_reset_token())

    primeiro = repository.consume_active_by_hash("hash-seguro", now)
    segundo = repository.consume_active_by_hash("hash-seguro", now)

    assert primeiro is not None
    assert segundo is None


def test_ConsumeActiveByHashTokenExpiradoRetornaNone() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(
        _create_reset_token(
            RequestedAt=now - timedelta(hours=2),
        )
    )

    assert repository.consume_active_by_hash("hash-seguro", now) is None
    assert repository.find_by_hash("hash-seguro").status == PasswordResetTokenStatus.ACTIVE


def test_ConsumeActiveByHashTokenUsadoOuRevogadoRetornaNone() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_reset_token(ResetTokenId="used", TokenHash="hash-used"))
    repository.save(_create_reset_token(ResetTokenId="rev", TokenHash="hash-rev"))
    repository.mark_used("used", now)
    repository.mark_revoked("rev", now, "motivo")

    assert repository.consume_active_by_hash("hash-used", now) is None
    assert repository.consume_active_by_hash("hash-rev", now) is None


def test_RevokeActiveByUserPreencheRevokedReason() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_reset_token())

    repository.revoke_active_by_user("user-001", now, "nova_solicitacao")

    token = repository.find_by_hash("hash-seguro")
    assert token is not None
    assert token.revoked_reason == "nova_solicitacao"


def test_RevokeActiveByUserNaoAlteraTokensFinais() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_reset_token(ResetTokenId="used", TokenHash="hash-used"))
    repository.mark_used("used", now - timedelta(seconds=1))

    total = repository.revoke_active_by_user("user-001", now, "nova_solicitacao")

    assert total == 0
    assert repository.find_by_hash("hash-used").status == PasswordResetTokenStatus.USED


def test_RevokeActiveByUserRevogaSomenteTokensAtivosDoUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_reset_token(ResetTokenId="active-1", TokenHash="hash-active-1"))
    repository.save(_create_reset_token(ResetTokenId="active-2", TokenHash="hash-active-2"))
    repository.save(
        _create_reset_token(
            ResetTokenId="other-user",
            UserId="user-002",
            TokenHash="hash-other-user",
        )
    )
    repository.mark_revoked("active-2", now - timedelta(seconds=1), "manual")

    revoked_count = repository.revoke_active_by_user("user-001", now, "new_reset")

    assert revoked_count == 1
    assert repository.find_by_hash("hash-active-1").status == PasswordResetTokenStatus.REVOKED
    assert repository.find_by_hash("hash-active-2").status == PasswordResetTokenStatus.REVOKED
    assert repository.find_by_hash("hash-other-user").status == PasswordResetTokenStatus.ACTIVE


def test_OperacoesRetornamFalseOuVazioParaTokenInexistente() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.find_by_hash("missing") is None
    assert repository.find_active_by_hash("missing") is None
    assert repository.find_active_by_user("missing") == []
    assert repository.mark_used("missing", now) is False
    assert repository.mark_expired("missing", now) is False
    assert repository.mark_revoked("missing", now, "manual") is False
    assert repository.revoke_active_by_user("missing", now, "manual") == 0
    assert repository.increment_attempt_count("missing", now) is False


def _build_repository() -> PostgresPasswordResetTokenRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    user_repository = PostgresUserRepository(session_factory)
    user_repository.save(_create_user("user-001"))
    user_repository.save(_create_user("user-002"))

    return PostgresPasswordResetTokenRepository(session_factory)


def _create_user(user_id: str) -> User:
    return User(
        user_id=user_id,
        email=f"{user_id}@sura.local",
        password_hash="hash-seguro",
        status=UserStatus.ACTIVE,
        roles=("admin",),
    )


def _create_reset_token(
    *,
    ResetTokenId: str = "reset-001",
    UserId: str = "user-001",
    TokenHash: str = "hash-seguro",
    RequestedAt: datetime | None = None,
) -> PasswordResetToken:
    return PasswordResetToken.create(
        reset_token_id=ResetTokenId,
        user_id=UserId,
        token_hash=TokenHash,
        requested_at=RequestedAt or datetime.now(UTC) - timedelta(seconds=10),
        reset_token_ttl_seconds=1800,
    )
