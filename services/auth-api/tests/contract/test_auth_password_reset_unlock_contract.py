"""Contrato da redefinicao de senha que encerra o bloqueio do login (SPEC-003, US1, T011).

So a redefinicao concluida (`resetPassword`) encerra o bloqueio (FR-015); solicitar o
codigo ou erra-lo nao encerra (US1-C9). Uma falha do bloqueio no `clear` nao muda o 200
da redefinicao (R5).
"""

from __future__ import annotations

from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError
from auth_api.domain.audit import AuditEventType

LOGIN_URL = "/api/v1/auth/login"
RESET_URL = "/api/v1/auth/password/reset"
NOVA_SENHA = "NovaSenha@123"


def _post_login(context, password: str = NOVA_SENHA):
    return context.Client.post(
        LOGIN_URL,
        json={"email": context.User.email, "password": password, "deviceIdentifier": "d-1"},
    )


def _bloquear(context) -> None:
    context.PasswordService.VerificationResult = False
    for _ in range(5):
        _post_login(context, "senha-errada")
    context.PasswordService.VerificationResult = True

    assert _post_login(context).status_code == 429


def test_Cenario8RedefinicaoConcluidaEncerraOBloqueio(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _bloquear(context)
    reset_token = context.obtain_reset_token()

    response = context.Client.post(
        RESET_URL,
        json={"resetToken": reset_token, "newPassword": NOVA_SENHA},
    )

    assert response.status_code == 200
    assert _post_login(context).status_code == 200

    desbloqueios = [
        event
        for event in context.AuditRepository.list_events()
        if event.event_type == AuditEventType.LOGIN_UNBLOCKED
    ]
    assert len(desbloqueios) == 1
    assert desbloqueios[0].reason == "passwordReset"
    assert desbloqueios[0].user_id == context.User.user_id


def test_Cenario8ARedefinicaoZeraAContagem(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _bloquear(context)
    reset_token = context.obtain_reset_token()
    context.Client.post(RESET_URL, json={"resetToken": reset_token, "newPassword": NOVA_SENHA})

    context.PasswordService.VerificationResult = False
    respostas = [_post_login(context, "senha-errada") for _ in range(4)]
    context.PasswordService.VerificationResult = True

    assert [response.status_code for response in respostas] == [401] * 4
    assert _post_login(context).status_code == 200


def test_Cenario9SoSolicitarOuErrarOCodigoMantemO429(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _bloquear(context)

    codigo = context.request_reset_code()
    codigo_errado = f"{(int(codigo) + 1) % 1_000_000:06d}"
    verificacao = context.Client.post(
        "/api/v1/auth/password/verify-code",
        json={"email": context.User.email, "code": codigo_errado},
    )

    assert verificacao.status_code != 200

    assert _post_login(context).status_code == 429


def test_FalhaDoBloqueioNoClearMantemO200(auth_http_lockout_context, monkeypatch) -> None:
    context = auth_http_lockout_context
    reset_token = context.obtain_reset_token()

    def clear_indisponivel(fp: str) -> bool:
        del fp
        raise LoginLockoutUnavailableError("indisponivel em teste")

    monkeypatch.setattr(context.LoginLockout, "clear", clear_indisponivel)

    response = context.Client.post(
        RESET_URL,
        json={"resetToken": reset_token, "newPassword": NOVA_SENHA},
    )

    assert response.status_code == 200
