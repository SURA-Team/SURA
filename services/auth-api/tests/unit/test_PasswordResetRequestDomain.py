"""Solicitacao de recuperacao com duas credenciais (TASK-AUTH-027, ADR-014)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from auth_api.domain.password_reset_request import (
    CODE_MAX_ATTEMPTS,
    EMAIL_SEND_FAILED_REASON,
    CodeVerificationOutcome,
    PasswordResetCodeStatus,
    PasswordResetRequest,
    PasswordResetTokenStatus,
    ResetTokenOutcome,
    supersede_previous,
    verify_latest_code,
)

NOW = datetime(2026, 10, 22, 10, 0, tzinfo=UTC)


def _request(
    *,
    request_id: str = "req-001",
    code_hash: str = "hash-do-codigo",
    requested_at: datetime = NOW,
) -> PasswordResetRequest:
    return PasswordResetRequest.create(
        request_id=request_id,
        user_id="user-001",
        code_hash=code_hash,
        requested_at=requested_at,
    )


def _verify(request: PasswordResetRequest, code_hash: str, at: datetime = NOW):
    return request.verify_code(code_hash, current_time=at, reset_token_hash="hash-do-token")


def test_CreateDefineCodigoAtivoComValidadeDeDezMinutosESemResetToken() -> None:
    request = _request()

    assert request.code_status == PasswordResetCodeStatus.ACTIVE
    assert request.code_expires_at == NOW + timedelta(minutes=10)
    assert request.code_attempt_count == 0
    assert request.reset_token_hash is None
    assert request.reset_token_status is None


def test_ReprNaoExpoeHashes() -> None:
    request = _request()
    _verify(request, "hash-do-codigo")

    assert "hash-do-codigo" not in repr(request)
    assert "hash-do-token" not in repr(request)


def test_CodigoCorretoEmiteResetTokenDeDezMinutos() -> None:
    request = _request()

    outcome = _verify(request, "hash-do-codigo", NOW + timedelta(minutes=3))

    assert outcome == CodeVerificationOutcome.VERIFIED
    assert request.code_status == PasswordResetCodeStatus.USED
    assert request.code_verified_at == NOW + timedelta(minutes=3)
    assert request.reset_token_hash == "hash-do-token"
    assert request.reset_token_status == PasswordResetTokenStatus.ACTIVE
    assert request.reset_token_expires_at == NOW + timedelta(minutes=13)


def test_CodigoErradoContaTentativaEAQuintaEsgotaOCodigo() -> None:
    request = _request()

    outcomes = [_verify(request, "errado") for _ in range(CODE_MAX_ATTEMPTS)]

    assert outcomes == [CodeVerificationOutcome.INVALID] * CODE_MAX_ATTEMPTS
    assert request.code_attempt_count == CODE_MAX_ATTEMPTS
    assert request.code_status == PasswordResetCodeStatus.ATTEMPTS_EXCEEDED
    assert _verify(request, "hash-do-codigo") == CodeVerificationOutcome.ATTEMPTS_EXCEEDED
    assert request.reset_token_hash is None


def test_CodigoEsgotadoComCodigoErradoContinuaInvalid() -> None:
    # Quem sinaliza ATTEMPTS_EXCEEDED a quem erra e o contador por e-mail, igual para
    # conta existente ou nao (revisao do SURA-Team/SURA#99).
    request = _request()

    for _ in range(CODE_MAX_ATTEMPTS):
        _verify(request, "errado")

    assert _verify(request, "errado") == CodeVerificationOutcome.INVALID
    assert request.code_attempt_count == CODE_MAX_ATTEMPTS


def test_CodigoCorretoNaQuintaTentativaAindaValida() -> None:
    request = _request()

    for _ in range(CODE_MAX_ATTEMPTS - 1):
        _verify(request, "errado")

    assert _verify(request, "hash-do-codigo") == CodeVerificationOutcome.VERIFIED


def test_CodigoExpiradoRespondeExpiredSemContarTentativa() -> None:
    request = _request()
    depois = NOW + timedelta(minutes=10)

    assert _verify(request, "hash-do-codigo", depois) == CodeVerificationOutcome.EXPIRED
    assert _verify(request, "errado", depois) == CodeVerificationOutcome.INVALID
    assert request.code_attempt_count == 0


def test_CodigoUsadoOuRevogadoRespondeAlreadyUsed() -> None:
    usado = _request()
    _verify(usado, "hash-do-codigo")
    revogado = _request()
    revogado.revoke(revoked_at=NOW, reason="new_password_reset_requested")

    assert _verify(usado, "hash-do-codigo") == CodeVerificationOutcome.ALREADY_USED
    assert _verify(revogado, "hash-do-codigo") == CodeVerificationOutcome.ALREADY_USED


def test_ResetTokenEConsumidoUmaUnicaVez() -> None:
    request = _request()
    _verify(request, "hash-do-codigo")

    assert request.consume_reset_token(current_time=NOW) == ResetTokenOutcome.ACCEPTED
    assert request.reset_token_status == PasswordResetTokenStatus.USED
    assert request.reset_token_used_at == NOW
    assert request.consume_reset_token(current_time=NOW) == ResetTokenOutcome.ALREADY_USED


def test_ResetTokenExpiraEmDezMinutos() -> None:
    request = _request()
    _verify(request, "hash-do-codigo")

    assert (
        request.consume_reset_token(current_time=NOW + timedelta(minutes=10))
        == ResetTokenOutcome.EXPIRED
    )
    assert request.reset_token_status == PasswordResetTokenStatus.ACTIVE


def test_ResetTokenSemValidacaoDoCodigoEInvalido() -> None:
    assert _request().consume_reset_token(current_time=NOW) == ResetTokenOutcome.INVALID


def test_RevokeRevogaCodigoEResetTokenAtivos() -> None:
    com_codigo = _request()
    com_token = _request()
    _verify(com_token, "hash-do-codigo")

    assert com_codigo.revoke(revoked_at=NOW, reason="motivo") is True
    assert com_token.revoke(revoked_at=NOW, reason="motivo") is True
    assert com_codigo.code_status == PasswordResetCodeStatus.REVOKED
    assert com_token.reset_token_status == PasswordResetTokenStatus.REVOKED
    assert com_token.revoked_reason == "motivo"
    assert com_token.consume_reset_token(current_time=NOW) == ResetTokenOutcome.ALREADY_USED


def test_RevokeNaoAlteraCredenciaisJaEncerradas() -> None:
    expirado = _request(requested_at=NOW - timedelta(hours=1))
    usado = _request()
    _verify(usado, "hash-do-codigo")
    usado.consume_reset_token(current_time=NOW)

    assert expirado.revoke(revoked_at=NOW, reason="motivo") is False
    assert usado.revoke(revoked_at=NOW, reason="motivo") is False
    assert expirado.revoked_reason is None
    assert usado.reset_token_status == PasswordResetTokenStatus.USED


def test_SupersedePreviousRevogaSoAsAnterioresANova() -> None:
    antiga = _request(request_id="req-a", requested_at=NOW - timedelta(minutes=2))
    nova = _request(request_id="req-b")
    posterior = _request(request_id="req-c", requested_at=NOW + timedelta(seconds=1))

    revogadas = supersede_previous(
        [antiga, nova, posterior],
        nova,
        revoked_at=NOW,
        reason="new_password_reset_requested",
    )

    assert revogadas == [antiga]
    assert nova.code_status == PasswordResetCodeStatus.ACTIVE
    assert posterior.code_status == PasswordResetCodeStatus.ACTIVE


def test_PedidosSimultaneosTerminamComUmUnicoCodigoAtivo() -> None:
    # Mesmo instante: a ordem por (requested_at, request_id) decide, e nenhum pedido
    # revoga o outro ao mesmo tempo (revisao do SURA-Team/SURA#99).
    primeiro = _request(request_id="req-1")
    segundo = _request(request_id="req-2")
    todos = [primeiro, segundo]

    supersede_previous(todos, primeiro, revoked_at=NOW, reason="novo")
    supersede_previous(todos, segundo, revoked_at=NOW, reason="novo")

    assert [r.code_status for r in todos] == [
        PasswordResetCodeStatus.REVOKED,
        PasswordResetCodeStatus.ACTIVE,
    ]


def test_SolicitacaoCujoEmailFalhouNaoSubstituiAAnterior() -> None:
    anterior = _request(request_id="req-a", code_hash="hash-anterior")
    falhou = _request(
        request_id="req-b",
        code_hash="hash-novo",
        requested_at=NOW + timedelta(seconds=60),
    )
    falhou.revoke(revoked_at=falhou.requested_at, reason=EMAIL_SEND_FAILED_REASON)

    outcome, alterada = verify_latest_code(
        [anterior, falhou],
        "hash-anterior",
        current_time=NOW + timedelta(seconds=90),
        reset_token_hash="hash-do-token",
    )

    assert outcome == CodeVerificationOutcome.VERIFIED
    assert alterada is anterior


def test_VerifyLatestCodeUsaASolicitacaoMaisRecente() -> None:
    antiga = _request(request_id="req-antiga", code_hash="hash-antigo")
    antiga.revoke(revoked_at=NOW, reason="new_password_reset_requested")
    atual = _request(
        request_id="req-atual",
        code_hash="hash-atual",
        requested_at=NOW + timedelta(seconds=60),
    )
    agora = NOW + timedelta(seconds=90)

    outcome, alterada = verify_latest_code(
        [atual, antiga],
        "hash-atual",
        current_time=agora,
        reset_token_hash="hash-do-token",
    )

    assert outcome == CodeVerificationOutcome.VERIFIED
    assert alterada is atual


def test_VerifyLatestCodeComCodigoAnteriorRespondeAlreadyUsedSemContarTentativa() -> None:
    antiga = _request(request_id="req-antiga", code_hash="hash-antigo")
    antiga.revoke(revoked_at=NOW, reason="new_password_reset_requested")
    atual = _request(
        request_id="req-atual",
        code_hash="hash-atual",
        requested_at=NOW + timedelta(seconds=60),
    )

    outcome, alterada = verify_latest_code(
        [antiga, atual],
        "hash-antigo",
        current_time=NOW + timedelta(seconds=90),
        reset_token_hash="hash-do-token",
    )

    assert outcome == CodeVerificationOutcome.ALREADY_USED
    assert alterada is None
    assert atual.code_attempt_count == 0


def test_VerifyLatestCodeSemSolicitacaoRespondeInvalid() -> None:
    outcome, alterada = verify_latest_code(
        [],
        "qualquer",
        current_time=NOW,
        reset_token_hash="hash-do-token",
    )

    assert outcome == CodeVerificationOutcome.INVALID
    assert alterada is None
