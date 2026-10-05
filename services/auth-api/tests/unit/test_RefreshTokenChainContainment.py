"""Contencao de reuse pela cadeia `replaced_by_token_id`, nos dois repositorios.

A renovacao sobre sessao encerrada cria sessao nova (TASK-AUTH-015), entao a cadeia de
substituicao pode atravessar sessoes. `mark_reused_and_revoke_chain` precisa alcancar
todos os descendentes e devolver exatamente as sessoes da cadeia (TASK-AUTH-016).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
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
    InMemoryRefreshTokenRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
)

AGORA = datetime.now(UTC)
SESSOES = ("session-0", "session-1", "session-2", "session-independente")


def _build_postgres() -> PostgresRefreshTokenRepository:
    """SQLite com FK ligada so nesta fixture, para reproduzir a FK auto-referente."""

    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _ligar_foreign_keys(dbapi_connection, _) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    PostgresUserRepository(factory).save(
        User(user_id="user-001", email="a@sura.local", password_hash="h", status=UserStatus.ACTIVE, roles=())
    )

    for session_id in SESSOES:
        PostgresSessionRepository(factory).save(
            Session.create(session_id=session_id, user_id="user-001", started_at=AGORA - timedelta(seconds=10))
        )

    return PostgresRefreshTokenRepository(factory)


@pytest.fixture(params=["memoria", "postgres"])
def repositorio(request):
    return InMemoryRefreshTokenRepository() if request.param == "memoria" else _build_postgres()


def _token(indice: int | str, sessao: str) -> RefreshToken:
    return RefreshToken.create(
        refresh_token_id=f"rt-{indice}",
        user_id="user-001",
        session_id=sessao,
        token_hash=f"hash-rt-{indice}",
        issued_at=AGORA - timedelta(seconds=10),
        refresh_token_ttl_seconds=86400,
    )


def _salvar_cadeia(repositorio, *sessoes: str) -> None:
    """Monta R0 -> R1 -> ..., cada no na sessao informada; so o ultimo fica ACTIVE."""

    tokens = [_token(indice, sessao) for indice, sessao in enumerate(sessoes)]

    for indice, token in enumerate(tokens[:-1]):
        token.mark_rotated(replaced_by_token_id=tokens[indice + 1].refresh_token_id)

    # Do fim para o inicio: o alvo da FK auto-referente existe antes do ponteiro.
    for token in reversed(tokens):
        repositorio.save(token)


def _status(repositorio, indice: int | str) -> RefreshTokenStatus:
    return repositorio.find_by_hash(f"hash-rt-{indice}").status


def test_TokenInexistenteRetornaTuplaVazia(repositorio) -> None:
    assert repositorio.mark_reused_and_revoke_chain("rt-inexistente", AGORA) == ()


def test_TokenSemDescendenteMarcaSomenteEleComoReused(repositorio) -> None:
    _salvar_cadeia(repositorio, "session-0")

    assert repositorio.mark_reused_and_revoke_chain("rt-0", AGORA) == ("session-0",)

    reutilizado = repositorio.find_by_hash("hash-rt-0")

    assert (reutilizado.status, reutilizado.reuse_detected_at) == (RefreshTokenStatus.REUSED, AGORA)


def test_ContemFilhoEmOutraSessao(repositorio) -> None:
    _salvar_cadeia(repositorio, "session-0", "session-1")

    assert repositorio.mark_reused_and_revoke_chain("rt-0", AGORA) == ("session-0", "session-1")
    assert (_status(repositorio, 0), _status(repositorio, 1)) == (RefreshTokenStatus.REUSED, RefreshTokenStatus.REVOKED)
    assert repositorio.find_active_by_session("session-1") == []


def test_AlcancaTodaACadeiaDeTresSessoesPreservandoOHistorico(repositorio) -> None:
    _salvar_cadeia(repositorio, "session-0", "session-1", "session-2")

    assert repositorio.mark_reused_and_revoke_chain("rt-0", AGORA) == ("session-0", "session-1", "session-2")
    # R1 estava ROTATED e guarda o historico; R2 era o unico que ainda renovava.
    assert [_status(repositorio, i) for i in range(3)] == [
        RefreshTokenStatus.REUSED,
        RefreshTokenStatus.ROTATED,
        RefreshTokenStatus.REVOKED,
    ]


def test_NaoDuplicaSessaoRepetidaNaCadeia(repositorio) -> None:
    _salvar_cadeia(repositorio, "session-0", "session-0", "session-1")

    assert repositorio.mark_reused_and_revoke_chain("rt-0", AGORA) == ("session-0", "session-1")
    assert _status(repositorio, 2) == RefreshTokenStatus.REVOKED


def test_AtravessaDescendenteJaRevogado(repositorio) -> None:
    _salvar_cadeia(repositorio, "session-0", "session-1", "session-2")
    revogado_antes = AGORA - timedelta(minutes=1)
    repositorio.mark_revoked("rt-1", revogado_antes, "logout")

    assert repositorio.mark_reused_and_revoke_chain("rt-0", AGORA) == ("session-0", "session-1", "session-2")
    assert _status(repositorio, 2) == RefreshTokenStatus.REVOKED
    assert repositorio.find_by_hash("hash-rt-1").revoked_at == revogado_antes


def test_NaoEntraEmLoopComCicloArtificial(repositorio) -> None:
    # Ciclo so ocorre por corrupcao de dados; a protecao `visited` encerra a caminhada.
    _salvar_cadeia(repositorio, "session-0", "session-1")
    ciclico = repositorio.find_by_hash("hash-rt-1")
    ciclico.replaced_by_token_id = "rt-0"
    repositorio.save(ciclico)

    assert repositorio.mark_reused_and_revoke_chain("rt-0", AGORA) == ("session-0", "session-1")
    assert (_status(repositorio, 0), _status(repositorio, 1)) == (RefreshTokenStatus.REUSED, RefreshTokenStatus.REVOKED)


def test_NaoAlcancaSessaoForaDaCadeia(repositorio) -> None:
    _salvar_cadeia(repositorio, "session-0", "session-1")
    repositorio.save(_token("independente", "session-independente"))

    assert "session-independente" not in repositorio.mark_reused_and_revoke_chain("rt-0", AGORA)
    assert _status(repositorio, "independente") == RefreshTokenStatus.ACTIVE
    assert repositorio.find_active_by_session("session-independente") != []
