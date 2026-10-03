from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import inspect
from sqlalchemy.pool import StaticPool

from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    Session,
    SessionStatus,
)
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.database.models import SessionModel
from auth_api.infrastructure.repositories import (
    PostgresSessionRepository,
    PostgresUserRepository,
)


def test_SaveEGetByIdRetornaSessaoPersistida() -> None:
    repository = _build_repository()
    session = _create_session()

    repository.save(session)
    persisted_session = repository.get_by_id("session-001")

    assert persisted_session is not None
    assert persisted_session.session_id == "session-001"
    assert persisted_session.user_id == "user-001"
    assert persisted_session.status == SessionStatus.ACTIVE
    assert persisted_session.expires_at == session.expires_at


def test_SchemaMantemColunasLegadasDaConfirmacaoNullableEInertes() -> None:
    # TASK-AUTH-015: as colunas da confirmacao de atividade descontinuada continuam
    # fisicamente no banco, mas nullable e sem comportamento. Isso mantem o schema
    # criado do zero equivalente ao schema migrado.
    engine = _build_engine()
    colunas = {coluna["name"]: coluna["nullable"] for coluna in inspect(engine).get_columns("sessions")}

    assert colunas["activity_confirmation_required_at"] is True
    assert colunas["confirmed_at"] is True


def test_SessaoNovaGravaNullNasColunasLegadasEExpiresAtNoTeto() -> None:
    engine = _build_engine()
    session_factory = create_session_factory(engine)
    repository = PostgresSessionRepository(session_factory)
    session = _create_session()

    repository.save(session)

    with session_factory() as db_session:
        persisted_model = db_session.get(SessionModel, "session-001")

        assert persisted_model.activity_confirmation_required_at is None
        assert persisted_model.confirmed_at is None

    # `expires_at` e comparado pelo objeto de dominio: o SQLite devolve datetime
    # naive no atributo ORM, e a normalizacao para UTC aware acontece em to_domain.
    persisted_session = repository.get_by_id("session-001")

    assert persisted_session is not None
    assert persisted_session.started_at == session.started_at
    assert persisted_session.last_activity_at == session.last_activity_at
    assert persisted_session.expires_at == session.started_at + timedelta(
        seconds=DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS
    )
    assert persisted_session.absolute_expires_at == persisted_session.expires_at


def test_GetActiveByIdRetornaSomenteSessaoAtivaENaoExpirada() -> None:
    repository = _build_repository()
    agora = datetime.now(UTC)
    active_session = _create_session(SessionId="session-active")
    inactive_session = Session.create(
        session_id="session-inativa",
        user_id="user-001",
        started_at=agora - timedelta(seconds=1801),
    )
    capped_session = Session.create(
        session_id="session-no-teto",
        user_id="user-001",
        started_at=agora - timedelta(seconds=43200),
    )
    capped_session.update_last_activity(agora - timedelta(seconds=10))

    repository.save(active_session)
    repository.save(inactive_session)
    repository.save(capped_session)

    assert repository.get_active_by_id("session-active") is not None
    assert repository.get_active_by_id("session-inativa") is None
    assert repository.get_active_by_id("session-no-teto") is None


def test_MarkExpiredIfDueExpiraSessaoVencidaUmaUnicaVez() -> None:
    repository = _build_repository()
    session = _create_session()
    repository.save(session)
    vencimento = session.started_at + timedelta(seconds=1800)

    assert repository.mark_expired_if_due("session-001", vencimento) is True
    # A segunda tentativa nao efetiva nenhuma transicao: a sessao ja esta EXPIRED.
    assert repository.mark_expired_if_due("session-001", vencimento) is False

    persisted_session = repository.get_by_id("session-001")

    assert persisted_session.status == SessionStatus.EXPIRED
    assert persisted_session.end_reason == "expired"
    assert persisted_session.ended_at == vencimento


def test_MarkExpiredIfDueNaoExpiraSessaoValidaNemAtividadeMaisRecente() -> None:
    repository = _build_repository()
    session = _create_session()
    repository.save(session)

    assert repository.mark_expired_if_due(
        "session-001",
        session.started_at + timedelta(seconds=1799),
    ) is False

    # Uma atividade posterior a leitura antiga torna a sessao valida em 1800 s.
    repository.update_last_activity("session-001", session.started_at + timedelta(seconds=1799))

    assert repository.mark_expired_if_due(
        "session-001",
        session.started_at + timedelta(seconds=1800),
    ) is False
    assert repository.get_by_id("session-001").status == SessionStatus.ACTIVE


def test_MarkExpiredIfDueExpiraPeloTetoMesmoComAtividadeRecente() -> None:
    repository = _build_repository()
    session = _create_session()
    repository.save(session)
    teto = session.started_at + timedelta(seconds=43200)
    repository.update_last_activity("session-001", teto - timedelta(seconds=10))

    assert repository.mark_expired_if_due("session-001", teto) is True


def test_MarkExpiredIfDueNuncaAlteraSessaoEncerradaPorDecisao() -> None:
    repository = _build_repository()
    agora = datetime.now(UTC)

    for session_id, action, expected_status in [
        ("logged-out", lambda sid: repository.mark_logged_out(sid, "logout"), SessionStatus.LOGGED_OUT),
        ("revoked", lambda sid: repository.revoke(sid, "admin"), SessionStatus.REVOKED),
        ("compromised", lambda sid: repository.mark_compromised(sid, "reuse"), SessionStatus.COMPROMISED),
    ]:
        repository.save(_create_session(SessionId=session_id))
        action(session_id)

        assert repository.mark_expired_if_due(session_id, agora + timedelta(days=2)) is False
        assert repository.get_by_id(session_id).status == expected_status


def test_LogoutRevokedECompromisedAtualizamStatusEMotivo() -> None:
    repository = _build_repository()

    for session_id, action, expected_status, reason in [
        ("logged-out", repository.mark_logged_out, SessionStatus.LOGGED_OUT, "logout"),
        ("revoked", repository.revoke, SessionStatus.REVOKED, "admin"),
        ("compromised", repository.mark_compromised, SessionStatus.COMPROMISED, "reuse"),
    ]:
        repository.save(_create_session(SessionId=session_id))

        result = action(session_id, reason)
        persisted_session = repository.get_by_id(session_id)

        assert result is True
        assert persisted_session is not None
        assert persisted_session.status == expected_status
        assert persisted_session.end_reason == reason
        assert persisted_session.ended_at is not None


def test_UpdateLastActivityAtualizaHorarioSemEstenderExpiracao() -> None:
    repository = _build_repository()
    session = _create_session()
    repository.save(session)
    new_activity_at = session.started_at + timedelta(minutes=10)

    updated = repository.update_last_activity("session-001", new_activity_at)
    persisted_session = repository.get_by_id("session-001")

    assert updated is True
    assert persisted_session is not None
    assert persisted_session.last_activity_at == new_activity_at
    assert persisted_session.expires_at == session.expires_at


def test_UpdateLastActivityNaoRetrocedeNemAceitaInstanteIgual() -> None:
    repository = _build_repository()
    session = _create_session()
    repository.save(session)
    t2 = session.started_at + timedelta(minutes=10)
    t1 = session.started_at + timedelta(minutes=5)

    assert repository.update_last_activity("session-001", t2) is True
    assert repository.update_last_activity("session-001", t1) is False
    assert repository.get_by_id("session-001").last_activity_at == t2
    assert repository.update_last_activity("session-001", t2) is False
    assert repository.get_by_id("session-001").last_activity_at == t2


def test_UpdateLastActivityNaoEscreveEmSessaoEncerrada() -> None:
    repository = _build_repository()
    agora = datetime.now(UTC)

    for session_id, encerrar in [
        ("session-revogada", lambda sid: repository.revoke(sid, "admin")),
        ("session-logout", lambda sid: repository.mark_logged_out(sid, "logout")),
        ("session-comprometida", lambda sid: repository.mark_compromised(sid, "reuse")),
        (
            "session-expirada",
            lambda sid: repository.mark_expired_if_due(sid, agora + timedelta(days=1)),
        ),
    ]:
        session = _create_session(SessionId=session_id)
        repository.save(session)
        encerrar(session_id)

        assert repository.update_last_activity(session_id, agora + timedelta(minutes=5)) is False
        assert repository.get_by_id(session_id).last_activity_at == session.last_activity_at


def test_OperacoesRetornamFalseParaSessaoInexistente() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.mark_expired_if_due("missing", now) is False
    assert repository.revoke("missing", "admin") is False
    assert repository.mark_logged_out("missing", "logout") is False
    assert repository.mark_compromised("missing", "reuse") is False
    assert repository.update_last_activity("missing", now) is False


def test_RevokeActiveByUserRevogaSessoesAtivasDoUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_session("session-a"))
    repository.save(_create_session("session-b"))

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 2
    assert repository.get_by_id("session-a").status == SessionStatus.REVOKED
    assert repository.get_by_id("session-a").end_reason == "password_reset"
    assert repository.get_by_id("session-b").status == SessionStatus.REVOKED


def test_RevokeActiveByUserNaoRevogaSessaoJaRevogada() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_session("session-001"))
    repository.revoke("session-001", "motivo-anterior")

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 0
    assert repository.get_by_id("session-001").status == SessionStatus.REVOKED
    assert repository.get_by_id("session-001").end_reason == "motivo-anterior"


def test_RevokeActiveByUserNaoRevogaSessoesDeOutroUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    sessao_alvo = _create_session("session-alvo")
    sessao_outro = _create_session("session-outro", UserId="user-outro")

    repository.save(sessao_alvo)
    repository.save(sessao_outro)

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 1
    assert repository.get_by_id("session-alvo").status == SessionStatus.REVOKED
    assert repository.get_by_id("session-outro").status == SessionStatus.ACTIVE


def test_RevokeActiveByUserNaoRevogaSessaoExpirada() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    sessao_expirada = Session.create(
        session_id="session-expirada",
        user_id="user-001",
        started_at=now - timedelta(days=2),
    )

    repository.save(sessao_expirada)

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 0
    assert repository.get_by_id("session-expirada").status == SessionStatus.ACTIVE


def test_RevokeActiveByUserRetornaZeroParaUsuarioSemSessoes() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.revoke_active_by_user("user-inexistente", now, "password_reset") == 0


def _build_repository(
    *,
    inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
) -> PostgresSessionRepository:
    engine = _build_engine()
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
    return PostgresSessionRepository(
        session_factory,
        inactivity_timeout_seconds=inactivity_timeout_seconds,
        absolute_timeout_seconds=absolute_timeout_seconds,
    )


def _build_engine():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    return engine


def _create_session(SessionId: str = "session-001", UserId: str = "user-001") -> Session:
    return Session.create(
        session_id=SessionId,
        user_id=UserId,
        started_at=datetime.now(UTC) - timedelta(seconds=10),
    )
