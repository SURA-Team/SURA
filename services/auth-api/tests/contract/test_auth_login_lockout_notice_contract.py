"""Contrato do e-mail de aviso do bloqueio do login (SPEC-003, US1, T010, FR-016, R7)."""

from __future__ import annotations

from datetime import timedelta

from auth_api.domain.email_fingerprint import email_fingerprint

LOGIN_URL = "/api/v1/auth/login"


def _bloquear(context, email: str):
    context.PasswordService.VerificationResult = False
    respostas = [
        context.Client.post(
            LOGIN_URL,
            json={"email": email, "password": "senha-errada", "deviceIdentifier": "d-1"},
        )
        for _ in range(5)
    ]
    context.PasswordService.VerificationResult = True

    return respostas[-1]


def test_Cenario10PrimeiroBloqueioEnviaUmAvisoDepoisDaResposta(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context

    quinta = _bloquear(context, context.User.email)

    assert quinta.status_code == 401
    # O TestClient executa as BackgroundTasks depois de montar a resposta.
    notices = context.LoginLockoutEmailSender.Notices
    assert len(notices) == 1
    assert notices[0].Email == context.User.email
    assert notices[0].BlockedUntil == context.Clock.CurrentTime + timedelta(seconds=300)


def test_Cenario11NovoBloqueioEmMenosDeUmaHoraNaoEnvia(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _bloquear(context, context.User.email)

    context.Clock.CurrentTime += timedelta(minutes=10)
    _bloquear(context, context.User.email)

    assert len(context.LoginLockoutEmailSender.Notices) == 1

    context.Clock.CurrentTime += timedelta(minutes=51)
    _bloquear(context, context.User.email)

    assert len(context.LoginLockoutEmailSender.Notices) == 2


def test_Cenario12EmailInexistenteNaoRecebeAvisoMasATravaETomada(
    auth_http_lockout_context,
) -> None:
    context = auth_http_lockout_context
    email = "nao-existe@example.com"

    _bloquear(context, email)

    assert context.LoginLockoutEmailSender.Notices == []
    assert context.LoginLockout.claim_notice(email_fingerprint(email)) is False


def test_Cenario12ConviteExpiradoOuInativoNaoRecebeAviso(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context

    for email in ("convite-expirado@example.com", "inativo@example.com"):
        assert _bloquear(context, email).status_code == 401
        assert context.LoginLockout.claim_notice(email_fingerprint(email)) is False

    assert context.LoginLockoutEmailSender.Notices == []


def test_FalhaDoRemetenteNaoMudaA401NemDesfazOBloqueio(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    context.LoginLockoutEmailSender.Failure = ConnectionError("smtp fora em teste")

    quinta = _bloquear(context, context.User.email)
    sexta = context.Client.post(
        LOGIN_URL,
        json={"email": context.User.email, "password": "senha-segura", "deviceIdentifier": "d-1"},
    )

    assert quinta.status_code == 401
    assert quinta.json()["error"]["code"] == "AUTH_LOGIN_FAILED"
    assert sexta.status_code == 429
