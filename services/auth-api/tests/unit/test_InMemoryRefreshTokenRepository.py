from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

import pytest

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.infrastructure.repositories import InMemoryRefreshTokenRepository


def CriarHash(Valor: str) -> str:
    return hashlib.sha256(Valor.encode("utf-8")).hexdigest()


def CriarRefreshToken(
    *,
    RefreshTokenId: str = "rt-001",
    SessionId: str = "session-001",
    TokenHash: str | None = None,
    IssuedAt: datetime | None = None,
    TtlSeconds: int = 86400,
) -> RefreshToken:
    return RefreshToken.create(
        refresh_token_id=RefreshTokenId,
        user_id="user-001",
        session_id=SessionId,
        token_hash=TokenHash or CriarHash(f"valor-simulado-{RefreshTokenId}"),
        issued_at=IssuedAt or datetime.now(UTC),
        refresh_token_ttl_seconds=TtlSeconds,
    )


def test_SaveEFindByHashRetornaRefreshToken() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    refresh_token = CriarRefreshToken()

    repositorio.save(refresh_token)

    token_salvo = repositorio.find_by_hash(refresh_token.token_hash)

    assert token_salvo is not None
    assert token_salvo.refresh_token_id == refresh_token.refresh_token_id
    assert token_salvo.token_hash == refresh_token.token_hash


def test_FindByHashRetornaNoneParaHashInexistente() -> None:
    repositorio = InMemoryRefreshTokenRepository()

    assert repositorio.find_by_hash("hash-inexistente") is None


def test_FindActiveByHashRetornaSomenteTokenAtivo() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    refresh_token = CriarRefreshToken()
    repositorio.save(refresh_token)

    token_ativo = repositorio.find_active_by_hash(refresh_token.token_hash)

    assert token_ativo is not None
    assert token_ativo.status == RefreshTokenStatus.ACTIVE


def test_FindActiveByHashNaoRetornaTokenExpirado() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    refresh_token = CriarRefreshToken(
        IssuedAt=datetime.now(UTC) - timedelta(seconds=10),
        TtlSeconds=1,
    )
    repositorio.save(refresh_token)

    assert repositorio.find_active_by_hash(refresh_token.token_hash) is None


def test_RotateActiveByHashRotacionaPaiEPersisteFilhoAtomicamente() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    rotated_at = datetime.now(UTC)
    refresh_token = CriarRefreshToken()
    substituto = CriarRefreshToken(RefreshTokenId="rt-002")
    repositorio.save(refresh_token)

    rotacionado = repositorio.rotate_active_by_hash(
        refresh_token.token_hash,
        substituto,
        rotated_at,
    )

    token_rotacionado = repositorio.find_by_hash(refresh_token.token_hash)
    token_novo = repositorio.find_by_hash(substituto.token_hash)

    assert rotacionado is not None
    assert rotacionado.status == RefreshTokenStatus.ROTATED
    assert token_rotacionado is not None
    assert token_rotacionado.status == RefreshTokenStatus.ROTATED
    assert token_rotacionado.replaced_by_token_id == "rt-002"
    assert token_rotacionado.revoked_at == rotated_at
    assert repositorio.find_active_by_hash(refresh_token.token_hash) is None
    assert token_novo is not None
    assert token_novo.status == RefreshTokenStatus.ACTIVE
    assert repositorio.find_active_by_hash(substituto.token_hash) is not None


@pytest.mark.parametrize("Estado", ["rotacionado", "revogado", "expirado", "inexistente"])
def test_RotateActiveByHashNaoRotacionaTokenInativoNemPersisteOSubstituto(Estado: str) -> None:
    repositorio = InMemoryRefreshTokenRepository()
    now = datetime.now(UTC)
    token = CriarRefreshToken(
        IssuedAt=now - timedelta(seconds=10),
        TtlSeconds=1 if Estado == "expirado" else 86400,
    )
    repositorio.save(token)

    if Estado == "rotacionado":
        assert repositorio.rotate_active_by_hash(token.token_hash, CriarRefreshToken(RefreshTokenId="rt-1"), now)
    elif Estado == "revogado":
        repositorio.mark_revoked(token.refresh_token_id, now, "logout")

    substituto = CriarRefreshToken(RefreshTokenId="rt-substituto")
    hash_apresentado = "hash-inexistente" if Estado == "inexistente" else token.token_hash

    assert repositorio.rotate_active_by_hash(hash_apresentado, substituto, now) is None
    assert repositorio.find_by_hash(substituto.token_hash) is None


def test_MarkRevokedDefineStatusERevokedAt() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    revoked_at = datetime.now(UTC)
    refresh_token = CriarRefreshToken()
    repositorio.save(refresh_token)

    assert repositorio.mark_revoked(refresh_token.refresh_token_id, revoked_at, "logout") is True

    token_revogado = repositorio.find_by_hash(refresh_token.token_hash)

    assert token_revogado is not None
    assert token_revogado.status == RefreshTokenStatus.REVOKED
    assert token_revogado.revoked_at == revoked_at
    assert repositorio.find_active_by_hash(refresh_token.token_hash) is None


def test_FindActiveBySessionListaTokensAtivosDaSessao() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    token_um = CriarRefreshToken(RefreshTokenId="rt-001", SessionId="session-001")
    token_dois = CriarRefreshToken(RefreshTokenId="rt-002", SessionId="session-001")
    token_outra_sessao = CriarRefreshToken(RefreshTokenId="rt-003", SessionId="session-002")
    repositorio.save(token_um)
    repositorio.save(token_dois)
    repositorio.save(token_outra_sessao)

    tokens_ativos = repositorio.find_active_by_session("session-001")

    assert {token.refresh_token_id for token in tokens_ativos} == {"rt-001", "rt-002"}


def test_RevokeAllBySessionRevogaSomenteTokensAtivosDaSessao() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    revoked_at = datetime.now(UTC)
    token_um = CriarRefreshToken(RefreshTokenId="rt-001", SessionId="session-001")
    token_dois = CriarRefreshToken(RefreshTokenId="rt-002", SessionId="session-001")
    token_outra_sessao = CriarRefreshToken(RefreshTokenId="rt-003", SessionId="session-002")
    token_ja_revogado = CriarRefreshToken(RefreshTokenId="rt-004", SessionId="session-001")
    token_ja_revogado.mark_revoked(revoked_at=revoked_at - timedelta(minutes=1))
    repositorio.save(token_um)
    repositorio.save(token_dois)
    repositorio.save(token_outra_sessao)
    repositorio.save(token_ja_revogado)

    total_revogado = repositorio.revoke_all_by_session("session-001", revoked_at, "logout")

    token_um_revogado = repositorio.find_by_hash(token_um.token_hash)
    token_dois_revogado = repositorio.find_by_hash(token_dois.token_hash)
    token_outra_sessao_salvo = repositorio.find_by_hash(token_outra_sessao.token_hash)
    token_ja_revogado_salvo = repositorio.find_by_hash(token_ja_revogado.token_hash)

    assert total_revogado == 2
    assert token_um_revogado is not None
    assert token_dois_revogado is not None
    assert token_outra_sessao_salvo is not None
    assert token_ja_revogado_salvo is not None
    assert token_um_revogado.status == RefreshTokenStatus.REVOKED
    assert token_dois_revogado.status == RefreshTokenStatus.REVOKED
    assert token_outra_sessao_salvo.status == RefreshTokenStatus.ACTIVE
    assert token_ja_revogado_salvo.revoked_at == revoked_at - timedelta(minutes=1)


def test_RepositorioNaoSalvaTokenBruto() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    valor_bruto_simulado = "valor-bruto-simulado"
    token_hash = CriarHash(valor_bruto_simulado)
    refresh_token = CriarRefreshToken(TokenHash=token_hash)

    repositorio.save(refresh_token)

    token_salvo = repositorio.find_by_hash(token_hash)

    assert token_salvo is not None
    assert token_salvo.token_hash == token_hash
    assert valor_bruto_simulado not in repr(token_salvo)
    assert valor_bruto_simulado not in str(token_salvo)
    assert token_hash not in repr(token_salvo)
    assert token_hash not in str(token_salvo)


def test_OperacoesRetornamFalseParaRefreshTokenInexistente() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    now = datetime.now(UTC)
    substituto = CriarRefreshToken(RefreshTokenId="rt-novo")

    assert repositorio.rotate_active_by_hash("hash-inexistente", substituto, now) is None
    assert repositorio.mark_revoked("rt-inexistente", now, "motivo") is False
    assert repositorio.mark_reused_and_revoke_chain("rt-inexistente", now) == ()


def test_RevokeActiveByUserRevogaTokensAtivosDoUsuario() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    now = datetime.now(UTC)
    token_1 = CriarRefreshToken(RefreshTokenId="rt-001", SessionId="session-001")
    token_2 = CriarRefreshToken(RefreshTokenId="rt-002", SessionId="session-002")
    repositorio.save(token_1)
    repositorio.save(token_2)

    revogados = repositorio.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 2
    assert repositorio.find_by_hash(token_1.token_hash).status == RefreshTokenStatus.REVOKED
    assert repositorio.find_by_hash(token_2.token_hash).status == RefreshTokenStatus.REVOKED


def test_RevokeActiveByUserNaoRevogaTokensDeOutroUsuario() -> None:
    from auth_api.domain.refresh_token import RefreshToken

    repositorio = InMemoryRefreshTokenRepository()
    now = datetime.now(UTC)
    token_alvo = CriarRefreshToken(RefreshTokenId="rt-alvo")
    token_outro = RefreshToken.create(
        refresh_token_id="rt-outro",
        user_id="user-outro",
        session_id="session-outro",
        token_hash=CriarHash("outro-valor"),
        issued_at=now - timedelta(seconds=10),
        refresh_token_ttl_seconds=86400,
    )
    repositorio.save(token_alvo)
    repositorio.save(token_outro)

    revogados = repositorio.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 1
    assert repositorio.find_by_hash(token_alvo.token_hash).status == RefreshTokenStatus.REVOKED
    assert repositorio.find_by_hash(token_outro.token_hash).status == RefreshTokenStatus.ACTIVE


def test_RevokeActiveByUserNaoRevogaTokenJaRevogado() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    now = datetime.now(UTC)
    token = CriarRefreshToken()
    token.mark_revoked(revoked_at=now - timedelta(minutes=1))
    repositorio.save(token)

    revogados = repositorio.revoke_active_by_user("user-001", now, "password_reset")

    assert revogados == 0


def test_RevokeActiveByUserRetornaZeroParaUsuarioSemTokens() -> None:
    repositorio = InMemoryRefreshTokenRepository()
    now = datetime.now(UTC)

    assert repositorio.revoke_active_by_user("user-inexistente", now, "password_reset") == 0
