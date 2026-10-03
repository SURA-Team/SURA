from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import event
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


def test_MarkRevokedAtualizaStatus() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    repository.save(_create_refresh_token(RefreshTokenId="revoked", TokenHash="hash-revoked"))

    revoked = repository.mark_revoked("revoked", now, "logout")
    revoked_token = repository.find_by_hash("hash-revoked")

    assert revoked is True
    assert revoked_token is not None
    assert revoked_token.status == RefreshTokenStatus.REVOKED
    assert revoked_token.revoked_at == now


def _salvar_cadeia(
    repository: PostgresRefreshTokenRepository,
    *,
    Sessoes: list[str],
) -> list[RefreshToken]:
    """Monta R0 -> R1 -> ... na ordem informada, cada no em uma sessao."""

    tokens = [
        _create_refresh_token(
            RefreshTokenId=f"rt-{indice}",
            TokenHash=f"hash-rt-{indice}",
            SessionId=sessao,
        )
        for indice, sessao in enumerate(Sessoes)
    ]

    for indice, token in enumerate(tokens[:-1]):
        token.mark_rotated(replaced_by_token_id=tokens[indice + 1].refresh_token_id)

    # Do fim para o inicio, para que o alvo da FK auto-referente exista antes do
    # ponteiro ser gravado.
    for token in reversed(tokens):
        repository.save(token)

    return tokens


def test_MarkReusedAndRevokeChainComTokenInexistenteRetornaTuplaVazia() -> None:
    repository = _build_repository()

    assert repository.mark_reused_and_revoke_chain("missing", datetime.now(UTC)) == ()


def test_MarkReusedAndRevokeChainComTokenSemDescendenteMarcaSomenteEle() -> None:
    repository = _build_repository()
    reused_at = datetime.now(UTC)
    repository.save(_create_refresh_token())

    sessoes = repository.mark_reused_and_revoke_chain("refresh-001", reused_at)

    reused_token = repository.find_by_hash("hash-seguro")

    assert sessoes == ("session-001",)
    assert reused_token is not None
    assert reused_token.status == RefreshTokenStatus.REUSED
    assert reused_token.reuse_detected_at == reused_at


def test_MarkReusedAndRevokeChainContemFilhoEmOutraSessao() -> None:
    repository = _build_repository(EnforceForeignKeys=True)
    reused_at = datetime.now(UTC)
    _salvar_cadeia(repository, Sessoes=["session-0", "session-1"])

    sessoes = repository.mark_reused_and_revoke_chain("rt-0", reused_at)

    assert sessoes == ("session-0", "session-1")
    assert repository.find_by_hash("hash-rt-0").status == RefreshTokenStatus.REUSED
    assert repository.find_by_hash("hash-rt-1").status == RefreshTokenStatus.REVOKED
    assert repository.find_active_by_session("session-1") == []


def test_MarkReusedAndRevokeChainAlcancaTodaACadeiaDeTresNos() -> None:
    repository = _build_repository(EnforceForeignKeys=True)
    reused_at = datetime.now(UTC)
    _salvar_cadeia(repository, Sessoes=["session-0", "session-1", "session-2"])

    sessoes = repository.mark_reused_and_revoke_chain("rt-0", reused_at)

    assert sessoes == ("session-0", "session-1", "session-2")
    assert repository.find_by_hash("hash-rt-0").status == RefreshTokenStatus.REUSED
    # R1 estava ROTATED: o historico da cadeia e preservado.
    assert repository.find_by_hash("hash-rt-1").status == RefreshTokenStatus.ROTATED
    # R2 era o unico que ainda concedia renovacao.
    assert repository.find_by_hash("hash-rt-2").status == RefreshTokenStatus.REVOKED
    assert all(
        repository.find_by_hash(f"hash-rt-{indice}").status != RefreshTokenStatus.ACTIVE
        for indice in range(3)
    )


def test_MarkReusedAndRevokeChainNaoDuplicaSessionIdRepetido() -> None:
    repository = _build_repository(EnforceForeignKeys=True)
    reused_at = datetime.now(UTC)
    _salvar_cadeia(repository, Sessoes=["session-0", "session-0", "session-1"])

    sessoes = repository.mark_reused_and_revoke_chain("rt-0", reused_at)

    assert sessoes == ("session-0", "session-1")
    assert repository.find_by_hash("hash-rt-2").status == RefreshTokenStatus.REVOKED


def test_MarkReusedAndRevokeChainAtravessaDescendenteRevogado() -> None:
    repository = _build_repository(EnforceForeignKeys=True)
    reused_at = datetime.now(UTC)
    _salvar_cadeia(repository, Sessoes=["session-0", "session-1", "session-2"])
    # R1 ja revogado antes do reuse: a caminhada nao pode parar nele.
    repository.mark_revoked("rt-1", reused_at - timedelta(minutes=1), "logout")

    sessoes = repository.mark_reused_and_revoke_chain("rt-0", reused_at)

    assert sessoes == ("session-0", "session-1", "session-2")
    assert repository.find_by_hash("hash-rt-2").status == RefreshTokenStatus.REVOKED
    assert repository.find_by_hash("hash-rt-1").revoked_at == reused_at - timedelta(minutes=1)


def test_MarkReusedAndRevokeChainNaoEntraEmLoopComCicloArtificial() -> None:
    repository = _build_repository()
    reused_at = datetime.now(UTC)
    tokens = _salvar_cadeia(repository, Sessoes=["session-0", "session-1"])
    # Ciclo artificial: so ocorre por corrupcao de dados, e a protecao `visited`
    # garante que a caminhada termina.
    ciclico = repository.find_by_hash("hash-rt-1")
    ciclico.replaced_by_token_id = tokens[0].refresh_token_id
    repository.save(ciclico)

    sessoes = repository.mark_reused_and_revoke_chain("rt-0", reused_at)

    assert sessoes == ("session-0", "session-1")
    assert repository.find_by_hash("hash-rt-0").status == RefreshTokenStatus.REUSED
    assert repository.find_by_hash("hash-rt-1").status == RefreshTokenStatus.REVOKED


def test_MarkReusedAndRevokeChainNaoAlcancaSessaoForaDaCadeia() -> None:
    repository = _build_repository(EnforceForeignKeys=True)
    reused_at = datetime.now(UTC)
    _salvar_cadeia(repository, Sessoes=["session-0", "session-1"])
    repository.save(
        _create_refresh_token(
            RefreshTokenId="rt-independente",
            TokenHash="hash-independente",
            SessionId="session-002",
        )
    )

    sessoes = repository.mark_reused_and_revoke_chain("rt-0", reused_at)

    assert "session-002" not in sessoes
    assert repository.find_by_hash("hash-independente").status == RefreshTokenStatus.ACTIVE
    assert repository.find_active_by_session("session-002") != []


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
    assert repository.mark_revoked("missing", now, "logout") is False
    assert repository.mark_reused_and_revoke_chain("missing", now) == ()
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


def _build_repository(*, EnforceForeignKeys: bool = False) -> PostgresRefreshTokenRepository:
    """Monta o repositorio sobre SQLite em memoria com usuario e sessoes semeados.

    `EnforceForeignKeys` liga o `PRAGMA foreign_keys=ON` **apenas nesta fixture**,
    para os testes que precisam reproduzir o enforcement real do PostgreSQL. O
    pragma nao e ligado globalmente: fazer isso poderia expor violacoes latentes em
    tabelas sem relacao com esta task.
    """

    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    if EnforceForeignKeys:

        @event.listens_for(engine, "connect")
        def _ligar_foreign_keys(dbapi_connection, _) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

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

    for session_id in ("session-001", "session-002", "session-0", "session-1", "session-2"):
        session_repository.save(_create_session(session_id))

    return PostgresRefreshTokenRepository(session_factory)


def _create_session(session_id: str) -> Session:
    return Session.create(
        session_id=session_id,
        user_id="user-001",
        started_at=datetime.now(UTC) - timedelta(seconds=10),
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
