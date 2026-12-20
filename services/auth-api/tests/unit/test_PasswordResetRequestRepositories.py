"""Repositorios das solicitacoes de recuperacao, em memoria e SQLAlchemy (TASK-AUTH-027)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.pool import StaticPool

from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.password_reset_request import (
    CodeVerificationOutcome,
    PasswordResetCodeStatus,
    PasswordResetRequest,
    PasswordResetTokenStatus,
    ResetTokenOutcome,
)
from auth_api.domain.user import User, UserCredential, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.database.models import PasswordResetRequestModel
from auth_api.infrastructure.repositories import (
    InMemoryPasswordResetRequestRepository,
    InMemoryUserRepository,
    PostgresCredentialRepository,
    PostgresPasswordResetRequestRepository,
)
from auth_api.settings import AuthSettings

NOW = datetime(2026, 10, 22, 10, 0, tzinfo=UTC)
RESEND = 60


def _in_memory():
    return InMemoryPasswordResetRequestRepository()


def _sqlalchemy():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    credentials = PostgresCredentialRepository(session_factory)
    for user_id in ("user-001", "user-002"):
        credentials.save(UserCredential(user_id=user_id, password_hash="hash", roles=("admin",)))

    return PostgresPasswordResetRequestRepository(session_factory)


@pytest.fixture(params=[_in_memory, _sqlalchemy], ids=["memoria", "sqlalchemy"])
def repository(request) -> object:
    factory: Callable[[], object] = request.param

    return factory()


def _request(
    *,
    request_id: str = "req-001",
    user_id: str = "user-001",
    code_hash: str = "hash-do-codigo",
    requested_at: datetime = NOW,
) -> PasswordResetRequest:
    return PasswordResetRequest.create(
        request_id=request_id,
        user_id=user_id,
        code_hash=code_hash,
        requested_at=requested_at,
    )


def _issue(repository, **kwargs) -> int:
    """Grava e, como depois do envio do e-mail, revoga as anteriores."""

    request = _request(**kwargs)
    repository.add(request)

    return repository.revoke_previous(
        request,
        revoked_at=request.requested_at,
        reason="new_password_reset_requested",
    )


def _verify(repository, code_hash: str = "hash-do-codigo", at: datetime = NOW, token: str = "t1"):
    return repository.verify_code(
        "user-001",
        code_hash,
        current_time=at,
        reset_token_hash=token,
        reset_token_ttl_seconds=600,
    )


def test_RevokePreviousRevogaSoAsSolicitacoesAnteriores(repository) -> None:
    primeiro = _issue(repository)
    segundo = _issue(
        repository,
        request_id="req-002",
        code_hash="hash-novo",
        requested_at=NOW + timedelta(seconds=RESEND),
    )

    assert (primeiro, segundo) == (0, 1)
    status = {r.request_id: r.code_status for r in repository.list_by_user("user-001")}
    assert status == {
        "req-001": PasswordResetCodeStatus.REVOKED,
        "req-002": PasswordResetCodeStatus.ACTIVE,
    }


def test_RevokePreviousDaMaisAntigaNaoDerrubaAMaisNova(repository) -> None:
    # Dois pedidos simultaneos: quem termina o envio por ultimo nao importa.
    antiga = _request()
    nova = _request(request_id="req-002", requested_at=NOW + timedelta(seconds=1))
    repository.add(antiga)
    repository.add(nova)

    assert repository.revoke_previous(nova, revoked_at=NOW, reason="novo") == 1
    assert repository.revoke_previous(antiga, revoked_at=NOW, reason="novo") == 0
    status = {r.request_id: r.code_status for r in repository.list_by_user("user-001")}
    assert status["req-002"] == PasswordResetCodeStatus.ACTIVE


def test_RevokePreviousDeOutroUsuarioNaoInterfere(repository) -> None:
    _issue(repository)

    assert _issue(repository, request_id="req-002", user_id="user-002") == 0
    assert repository.list_by_user("user-001")[0].code_status == PasswordResetCodeStatus.ACTIVE


def test_FindByResetTokenNaoConsome(repository) -> None:
    _issue(repository)
    _verify(repository, token="hash-do-token")

    encontrada = repository.find_by_reset_token("hash-do-token")

    assert encontrada is not None and encontrada.user_id == "user-001"
    assert encontrada.reset_token_status == PasswordResetTokenStatus.ACTIVE
    assert repository.find_by_reset_token("hash-inexistente") is None
    assert (
        repository.consume_reset_token("hash-do-token", current_time=NOW).outcome
        == ResetTokenOutcome.ACCEPTED
    )


def test_VerifyCodeGravaTentativasEResetToken(repository) -> None:
    _issue(repository)

    errado = _verify(repository, "hash-errado")
    certo = _verify(repository, token="hash-do-token")

    assert errado.outcome == CodeVerificationOutcome.INVALID
    assert certo.outcome == CodeVerificationOutcome.VERIFIED
    (stored,) = repository.list_by_user("user-001")
    assert stored.code_attempt_count == 1
    assert stored.code_status == PasswordResetCodeStatus.USED
    assert stored.reset_token_hash == "hash-do-token"
    assert stored.reset_token_status == PasswordResetTokenStatus.ACTIVE


def test_VerifyCodeEsgotaNaQuintaTentativa(repository) -> None:
    _issue(repository)

    outcomes = [_verify(repository, "hash-errado").outcome for _ in range(6)]

    # O codigo errado continua INVALID; ATTEMPTS_EXCEEDED a quem erra vem do contador
    # por e-mail do AuthService. O codigo certo, depois de esgotado, nao vale mais.
    assert outcomes == [CodeVerificationOutcome.INVALID] * 6
    assert _verify(repository).outcome == CodeVerificationOutcome.ATTEMPTS_EXCEEDED
    (stored,) = repository.list_by_user("user-001")
    assert stored.code_status == PasswordResetCodeStatus.ATTEMPTS_EXCEEDED
    assert stored.code_attempt_count == 5


def test_VerifyCodeSemSolicitacaoRespondeInvalid(repository) -> None:
    assert _verify(repository).outcome == CodeVerificationOutcome.INVALID


def test_ConsumeResetTokenUmaUnicaVez(repository) -> None:
    _issue(repository)
    _verify(repository, token="hash-do-token")

    primeiro = repository.consume_reset_token("hash-do-token", current_time=NOW)
    segundo = repository.consume_reset_token("hash-do-token", current_time=NOW)

    assert primeiro.outcome == ResetTokenOutcome.ACCEPTED
    assert primeiro.request is not None and primeiro.request.user_id == "user-001"
    assert segundo.outcome == ResetTokenOutcome.ALREADY_USED
    (stored,) = repository.list_by_user("user-001")
    assert stored.reset_token_status == PasswordResetTokenStatus.USED


def test_ConsumeResetTokenExpiradoOuDesconhecido(repository) -> None:
    _issue(repository)
    _verify(repository, token="hash-do-token")

    expirado = repository.consume_reset_token(
        "hash-do-token",
        current_time=NOW + timedelta(minutes=10),
    )
    desconhecido = repository.consume_reset_token("hash-inexistente", current_time=NOW)

    assert expirado.outcome == ResetTokenOutcome.EXPIRED
    assert desconhecido.outcome == ResetTokenOutcome.INVALID
    assert desconhecido.request is None


def test_RevokeERevokeActiveByUser(repository) -> None:
    _issue(repository)
    _issue(repository, request_id="req-002", user_id="user-002")

    assert repository.revoke("req-001", revoked_at=NOW, reason="email_send_failed") is True
    assert repository.revoke("req-001", revoked_at=NOW, reason="outro") is False
    assert repository.revoke("req-inexistente", revoked_at=NOW, reason="outro") is False
    assert repository.revoke_active_by_user("user-002", revoked_at=NOW, reason="concluida") == 1
    assert repository.revoke_active_by_user("user-002", revoked_at=NOW, reason="concluida") == 0
    (stored,) = repository.list_by_user("user-001")
    assert stored.revoked_reason == "email_send_failed"


def test_ModelConverteDomainEDepoisDomainSemPerda() -> None:
    request = _request()
    request.verify_code("hash-do-codigo", current_time=NOW, reset_token_hash="hash-do-token")

    model = PasswordResetRequestModel.create(request)

    assert model.to_domain() == request
    assert "hash-do-codigo" not in repr(model)
    assert "hash-do-token" not in repr(model)


class _CodeSender:
    def __init__(self) -> None:
        self.codes: list[str] = []

    def send_password_reset_code(self, *, email: str, code: str, expires_at: datetime) -> None:
        del email, expires_at
        self.codes.append(code)


def test_BancoNaoGuardaCodigoNemResetTokenEmTextoClaro() -> None:
    # Criterio da TASK-AUTH-027: a consulta ao banco nao revela as credenciais.
    repository = _sqlalchemy()
    sender = _CodeSender()
    user = User(
        user_id="user-001",
        email="alice@example.com",
        password_hash="hash",
        status=UserStatus.ACTIVE,
        roles=("operador",),
    )
    service = AuthService(
        InMemoryUserRepository((user,)),
        PasswordService(),
        JwtTokenService(settings=AuthSettings()),
        password_reset_request_repository=repository,
        password_reset_email_sender=sender,
        clock=lambda: NOW,
    )
    service.request_password_reset(user.email)
    (codigo,) = sender.codes
    reset_token = service.verify_password_code(user.email, codigo)["data"]["reset_token"]

    with repository._session_factory() as session:
        linhas = session.execute(text("SELECT * FROM password_reset_requests")).all()

    conteudo = repr(linhas)
    assert len(linhas) == 1
    assert codigo not in conteudo
    assert reset_token not in conteudo
