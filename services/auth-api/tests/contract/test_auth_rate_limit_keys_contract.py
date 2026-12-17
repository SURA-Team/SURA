"""Nenhuma chave de contador leva e-mail, token ou senha (SPEC-003, US2, T024, FR-007, SC-004)."""

from __future__ import annotations

from datetime import datetime

from fastapi.testclient import TestClient

from auth_api.api.dependencies import get_password_change_service, get_rate_limiter
from auth_api.infrastructure.repositories import InMemoryRateLimiter
from auth_api.main import app

SENHA = "senha-segura"
NOVA_SENHA = "NovaSenha@123"


class RecordingRateLimiter(InMemoryRateLimiter):
    def __init__(self) -> None:
        super().__init__()
        self.keys: list[str] = []

    def hit(self, key: str, *, max_requests: int, window_seconds: int, current_time: datetime | None = None):
        self.keys.append(key)
        return super().hit(
            key,
            max_requests=max_requests,
            window_seconds=window_seconds,
            current_time=current_time,
        )


def _gravar_chaves_do_bloqueio(lockout, chaves: list[str]) -> None:
    for nome in ("reserve", "register_failure", "register_success", "release", "clear", "claim_notice"):
        original = getattr(lockout, nome)

        def gravar(fp, *args, _original=original, **kwargs):
            chaves.append(fp)
            return _original(fp, *args, **kwargs)

        setattr(lockout, nome, gravar)


def test_NenhumaChaveTemEmailTokenResetTokenNemSenha(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    limiter = RecordingRateLimiter()
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    chaves_do_bloqueio: list[str] = []
    _gravar_chaves_do_bloqueio(context.LoginLockout, chaves_do_bloqueio)
    email = context.User.email

    # Login com o e-mail em outra caixa, falha e sucesso.
    context.PasswordService.VerificationResult = False
    context.Client.post(
        "/api/v1/auth/login",
        json={"email": email.upper(), "password": "senha-errada", "deviceIdentifier": "d-1"},
    )
    context.PasswordService.VerificationResult = True
    sessao = context.login(password=SENHA)

    # Renovacao.
    renovado = context.Client.post(
        "/api/v1/auth/refresh", json={"refreshToken": sessao["refreshToken"]}
    )
    assert renovado.status_code == 200

    # Recuperacao: forgotPassword, verifyPasswordCode e resetPassword.
    reset_token = context.obtain_reset_token()
    redefinido = context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": reset_token, "newPassword": NOVA_SENHA},
    )
    assert redefinido.status_code == 200

    # changePassword: as chaves sao gravadas antes do servico de troca.
    acesso = context.login(password=NOVA_SENHA)["accessToken"]
    app.dependency_overrides[get_password_change_service] = lambda: object()
    TestClient(app, raise_server_exceptions=False).post(
        "/api/v1/auth/password/change",
        json={"currentPassword": NOVA_SENHA, "newPassword": "OutraSenha@123"},
        headers={"Authorization": f"Bearer {acesso}"},
    )

    prefixos = {chave.split(":", 1)[0] for chave in limiter.keys}
    assert {
        "login",
        "refresh_ip",
        "password_forgot_ip",
        "password_verify_code_ip",
        "password_reset_ip",
        "password_change_ip",
    } <= prefixos
    assert chaves_do_bloqueio

    segredos = [
        email.lower(),
        email.split("@")[0].lower(),
        SENHA,
        NOVA_SENHA,
        "senha-errada",
        sessao["accessToken"],
        sessao["refreshToken"],
        renovado.json()["data"]["refreshToken"],
        reset_token,
        acesso,
    ]
    for chave in [*limiter.keys, *chaves_do_bloqueio]:
        for segredo in segredos:
            assert segredo not in chave.lower(), (chave, "contem dado sensivel")
