from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.pool import StaticPool

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
)


def test_SaveFindByHashEPreservaRolesSemExporHashNoRepr() -> None:
    repository = _build_repository()
    refresh_token = _create_refresh_token()

    repository.save(refresh_token)
    persisted_refresh_token = repository.find_by_hash("hash-seguro")

    assert persisted_refresh_token is not None
    assert persisted_refresh_token.refresh_token_id == "refresh-001"
    assert persisted_refresh_token.user_id == "user-001"
    assert persisted_refresh_token.session_id == "session-001"
    assert persisted_refresh_token.status == RefreshTokenStatus.ACTIVE
    assert persisted_refresh_token.user_roles == ("admin", "operator")
    assert "hash-seguro" not in repr(persisted_refresh_token)
    assert "hash-seguro" not in str(persisted_refresh_token)


def test_FindActiveByHashRetornaSomenteTokenAtivoENaoExpirado() -> None:
    repository = _build_repository()
    active_refresh_token = _create_refresh_token(
        RefreshTokenId="refresh-active",
        TokenHash="hash-active",
    )
    expired_refresh_token = _create_refresh_token(
        RefreshTokenId="refresh-expired",
        TokenHash="hash-expired",
        IssuedAt=datetime.now(UTC) - timedelta(days=2),
    )

    repository.save(active_refresh_token)
    repository.save(expired_refresh_token)

    assert repository.find_active_by_hash("hash-active") is not None
    assert repository.find_active_by_hash("hash-expired") is None
    assert repository.find_active_by_hash("missing") is None


def test_ConsumeActiveByHashRotacionaTokenAtivoUmaUnicaVez() -> None:
    repository = _build_repository()
    consumed_at = datetime.now(UTC)
    repository.save(_create_refresh_token())

    primeiro_consumo = repository.consume_active_by_hash("hash-seguro", "refresh-substituto", consumed_at)
    segundo_consumo = repository.consume_active_by_hash(
        "hash-seguro", "refresh-outro-substituto", consumed_at
    )

    token_persistido = repository.find_by_hash("hash-seguro")

    assert primeiro_consumo is not None
    assert primeiro_consumo.status == RefreshTokenStatus.ROTATED
    assert primeiro_consumo.replaced_by_token_id == "refresh-substituto"
    assert segundo_consumo is None
    assert token_persistido is not None
    assert token_persistido.status == RefreshTokenStatus.ROTATED
    assert token_persistido.replaced_by_token_id == "refresh-substituto"
    assert token_persistido.revoked_at == consumed_at


def test_ConsumeActiveByHashRetornaNoneParaTokenInativoOuExpiradoOuInexistente() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(
        _create_refresh_token(
            RefreshTokenId="expirado",
            TokenHash="hash-expirado",
            IssuedAt=now - timedelta(days=2),
        )
    )
    repository.save(_create_refresh_token(RefreshTokenId="revogado", TokenHash="hash-revogado"))
    repository.mark_revoked("revogado", now, "logout")

    assert repository.consume_active_by_hash("hash-expirado", "refresh-novo", now) is None
    assert repository.consume_active_by_hash("hash-revogado", "refresh-novo", now) is None
    assert repository.consume_active_by_hash("hash-inexistente", "refresh-novo", now) is None


def test_MarkRotatedRevokedEReusedAtualizamStatus() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_refresh_token(RefreshTokenId="rotated", TokenHash="hash-rotated"))
    repository.save(_create_refresh_token(RefreshTokenId="revoked", TokenHash="hash-revoked"))
    repository.save(_create_refresh_token(RefreshTokenId="reused", TokenHash="hash-reused"))

    rotated = repository.mark_rotated("rotated", "replacement", now)
    revoked = repository.mark_revoked("revoked", now, "logout")
    reused = repository.mark_reused("reused", now)

    rotated_token = repository.find_by_hash("hash-rotated")
    revoked_token = repository.find_by_hash("hash-revoked")
    reused_token = repository.find_by_hash("hash-reused")

    assert rotated is True
    assert rotated_token is not None
    assert rotated_token.status == RefreshTokenStatus.ROTATED
    assert rotated_token.replaced_by_token_id == "replacement"
    assert rotated_token.revoked_at == now

    assert revoked is True
    assert revoked_token is not None
    assert revoked_token.status == RefreshTokenStatus.REVOKED
    assert revoked_token.revoked_at == now

    assert reused is True
    assert reused_token is not None
    assert reused_token.status == RefreshTokenStatus.REUSED
    assert reused_token.reuse_detected_at == now


def test_FindActiveBySessionListaSomenteTokensAtivosDaSessao() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    active_refresh_token = _create_refresh_token(
        RefreshTokenId="active",
        TokenHash="hash-active",
    )
    other_session_refresh_token = _create_refresh_token(
        RefreshTokenId="other-session",
        TokenHash="hash-other",
        SessionId="session-002",
    )
    revoked_refresh_token = _create_refresh_token(
        RefreshTokenId="revoked",
        TokenHash="hash-revoked",
    )

    repository.save(active_refresh_token)
    repository.save(other_session_refresh_token)
    repository.save(revoked_refresh_token)
    repository.mark_revoked("revoked", now, "logout")

    active_tokens = repository.find_active_by_session("session-001")

    assert [token.refresh_token_id for token in active_tokens] == ["active"]


def test_RevokeAllBySessionRevogaSomenteTokensAtivosDaSessao() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_refresh_token(RefreshTokenId="active-1", TokenHash="hash-active-1"))
    repository.save(_create_refresh_token(RefreshTokenId="active-2", TokenHash="hash-active-2"))
    repository.save(
        _create_refresh_token(
            RefreshTokenId="other-session",
            TokenHash="hash-other-session",
            SessionId="session-002",
        )
    )
    repository.mark_revoked("active-2", now - timedelta(seconds=1), "logout")

    revoked_count = repository.revoke_all_by_session("session-001", now, "logout")

    assert revoked_count == 1
    assert repository.find_by_hash("hash-active-1").status == RefreshTokenStatus.REVOKED
    assert repository.find_by_hash("hash-active-2").status == RefreshTokenStatus.REVOKED
    assert repository.find_by_hash("hash-other-session").status == RefreshTokenStatus.ACTIVE


def test_OperacoesRetornamFalseOuVazioParaRefreshTokenInexistente() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.find_by_hash("missing") is None
    assert repository.find_active_by_hash("missing") is None
    assert repository.find_active_by_session("missing") == []
    assert repository.consume_active_by_hash("missing", "replacement", now) is None
    assert repository.mark_rotated("missing", "replacement", now) is False
    assert repository.mark_revoked("missing", now, "logout") is False
    assert repository.mark_reused("missing", now) is False
    assert repository.revoke_all_by_session("missing", now, "logout") == 0


def test_RevokeActiveByUserRevogaTokensAtivosDoUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_refresh_token(RefreshTokenId="rt-a", TokenHash="hash-a", SessionId="session-001"))
    repository.save(_create_refresh_token(RefreshTokenId="rt-b", TokenHash="hash-b", SessionId="session-002"))

    revogados = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 2
    assert repository.find_by_hash("hash-a").status == RefreshTokenStatus.REVOKED
    assert repository.find_by_hash("hash-b").status == RefreshTokenStatus.REVOKED


def test_RevokeActiveByUserNaoRevogaTokenJaRevogado() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_refresh_token(RefreshTokenId="rt-a", TokenHash="hash-a"))
    repository.mark_revoked("rt-a", now - timedelta(seconds=1), "logout")

    revogados = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 0
    assert repository.find_by_hash("hash-a").status == RefreshTokenStatus.REVOKED


def test_RevokeActiveByUserNaoRevogaTokensDeOutroUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    token_alvo = _create_refresh_token(RefreshTokenId="rt-alvo", TokenHash="hash-alvo")
    token_outro = RefreshToken.create(
        refresh_token_id="rt-outro",
        user_id="user-outro",
        session_id="session-outro",
        token_hash="hash-outro",
        issued_at=now - timedelta(seconds=10),
        refresh_token_ttl_seconds=86400,
    )

    repository.save(token_alvo)
    repository.save(token_outro)

    revogados = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 1
    assert repository.find_by_hash("hash-alvo").status == RefreshTokenStatus.REVOKED
    assert repository.find_by_hash("hash-outro").status == RefreshTokenStatus.ACTIVE


def test_RevokeActiveByUserNaoRevogaTokenExpirado() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    expired_refresh_token = _create_refresh_token(
        RefreshTokenId="rt-expirado",
        TokenHash="hash-expirado",
        IssuedAt=now - timedelta(days=2),
    )
    repository.save(expired_refresh_token)

    revogados = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 0
    assert repository.find_by_hash("hash-expirado").status == RefreshTokenStatus.ACTIVE


def test_RevokeActiveByUserRetornaZeroParaUsuarioSemTokens() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.revoke_active_by_user("user-inexistente", now, "password_reset") == 0


def _build_repository() -> PostgresRefreshTokenRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    PostgresUserRepository(session_factory).save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash="hash-seguro",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    session_repository = PostgresSessionRepository(session_factory)
    session_repository.save(_create_session("session-001"))
    session_repository.save(_create_session("session-002"))

    return PostgresRefreshTokenRepository(session_factory)


def _create_session(session_id: str) -> Session:
    return Session.create(
        session_id=session_id,
        user_id="user-001",
        started_at=datetime.now(UTC) - timedelta(seconds=10),
        session_ttl_seconds=3600,
        activity_prompt_after_seconds=2700,
    )


def _create_refresh_token(
    *,
    RefreshTokenId: str = "refresh-001",
    TokenHash: str = "hash-seguro",
    SessionId: str = "session-001",
    IssuedAt: datetime | None = None,
) -> RefreshToken:
    return RefreshToken.create(
        refresh_token_id=RefreshTokenId,
        user_id="user-001",
        session_id=SessionId,
        token_hash=TokenHash,
        issued_at=IssuedAt or datetime.now(UTC) - timedelta(seconds=10),
        refresh_token_ttl_seconds=86400,
        user_roles=("admin", "operator"),
    )
