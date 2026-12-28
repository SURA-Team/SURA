"""Recuperacao de senha em tres etapas: criterios de aceite da TASK-AUTH-027 (ADR-014)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from auth_api.api.dependencies import get_rate_limiter
from auth_api.application.auth_service import (
    PASSWORD_CODE_ALREADY_USED_CODE,
    PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE,
    PASSWORD_CODE_EXPIRED_CODE,
    PASSWORD_CODE_INVALID_CODE,
)
from auth_api.application.ports.password_code_failure_counter import (
    PasswordCodeFailureCounterUnavailableError,
)
from auth_api.domain.audit import AuditEventType

VERIFY_CODE_PATH = "/api/v1/auth/password/verify-code"


class FailingRateLimiter:
    def hit(self, key: str, *, max_requests: int, window_seconds: int, current_time=None):
        del key, max_requests, window_seconds, current_time
        raise RuntimeError("redis indisponivel em teste")


def _verify(auth_http_context, code: str, email: str | None = None):
    return auth_http_context.Client.post(
        VERIFY_CODE_PATH,
        json={"email": email or auth_http_context.User.email, "code": code},
    )


def _wrong_code(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def _advance_past_resend_interval(auth_http_context) -> None:
    """Avanca o relogio do servico e limpa o limitador, que usa o relogio real."""

    auth_http_context.Clock.CurrentTime += timedelta(seconds=60)
    auth_http_context.RateLimiter.clear()


def test_forgot_responde_igual_para_email_existente_e_inexistente(auth_http_context) -> None:
    existente = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )
    inexistente = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "ninguem@example.com"},
    )

    assert existente.status_code == inexistente.status_code == 200
    assert existente.json() == inexistente.json()
    assert len(auth_http_context.PasswordResetEmailSender.Emails) == 1


def test_codigo_tem_seis_digitos_e_expira_em_dez_minutos(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()
    email = auth_http_context.PasswordResetEmailSender.Emails[-1]

    assert len(code) == 6
    assert code.isdigit()
    assert email.ExpiresAt - auth_http_context.Clock.CurrentTime == timedelta(minutes=10)


def test_codigo_vale_ate_dez_minutos(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=599)

    assert _verify(auth_http_context, code).status_code == 200


def test_codigo_expirado_retorna_codigo_proprio(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=600)

    response = _verify(auth_http_context, code)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_CODE_EXPIRED_CODE


def test_novo_pedido_invalida_o_codigo_anterior(auth_http_context) -> None:
    primeiro = auth_http_context.request_reset_code()
    _advance_past_resend_interval(auth_http_context)
    segundo = auth_http_context.request_reset_code()
    if segundo == primeiro:
        pytest.skip("os dois codigos aleatorios coincidiram (1 em 1 milhao)")

    anterior = _verify(auth_http_context, primeiro)

    assert anterior.status_code == 400
    assert anterior.json()["error"]["code"] == PASSWORD_CODE_ALREADY_USED_CODE
    assert _verify(auth_http_context, segundo).status_code == 200


def test_reenvio_antes_de_sessenta_segundos_e_recusado(auth_http_context) -> None:
    auth_http_context.request_reset_code()

    reenvio = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )

    assert reenvio.status_code == 429
    assert reenvio.json()["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert int(reenvio.headers["Retry-After"]) <= 60
    assert len(auth_http_context.PasswordResetEmailSender.Emails) == 1


def test_reenvio_antes_de_sessenta_segundos_e_recusado_tambem_para_email_inexistente(
    auth_http_context,
) -> None:
    # O limite de reenvio nao revela a conta: vale igual para e-mail desconhecido.
    payload = {"email": "ninguem@example.com"}

    primeiro = auth_http_context.Client.post("/api/v1/auth/password/forgot", json=payload)
    reenvio = auth_http_context.Client.post("/api/v1/auth/password/forgot", json=payload)

    assert primeiro.status_code == 200
    assert reenvio.status_code == 429


def test_reenvio_depois_de_sessenta_segundos_envia_novo_codigo(auth_http_context) -> None:
    auth_http_context.request_reset_code()
    _advance_past_resend_interval(auth_http_context)

    auth_http_context.request_reset_code()

    assert len(auth_http_context.PasswordResetEmailSender.Emails) == 2


def test_sexta_tentativa_retorna_attempts_exceeded(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()
    errado = _wrong_code(code)

    tentativas = [_verify(auth_http_context, errado) for _ in range(5)]
    sexta = _verify(auth_http_context, code)

    assert [r.status_code for r in tentativas] == [400] * 5
    assert {r.json()["error"]["code"] for r in tentativas} == {PASSWORD_CODE_INVALID_CODE}
    assert sexta.status_code == 400
    assert sexta.json()["error"]["code"] == PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE


def test_sexta_tentativa_para_email_inexistente_responde_igual(auth_http_context) -> None:
    # Revisao do SURA-Team/SURA#99: a sexta tentativa nao revela se a conta existe.
    email = "ninguem@example.com"
    auth_http_context.Client.post("/api/v1/auth/password/forgot", json={"email": email})

    respostas = [_verify(auth_http_context, "123456", email=email) for _ in range(6)]

    assert [r.status_code for r in respostas] == [400] * 6
    assert [r.json()["error"]["code"] for r in respostas] == [PASSWORD_CODE_INVALID_CODE] * 5 + [
        PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE
    ]


def test_contador_indisponivel_recusa_verify_code_com_503(auth_http_context, monkeypatch) -> None:
    code = auth_http_context.request_reset_code()

    def indisponivel(key: str) -> int:
        raise PasswordCodeFailureCounterUnavailableError("redis fora do ar")

    monkeypatch.setattr(auth_http_context.PasswordCodeFailureCounter, "failures", indisponivel)

    response = _verify(auth_http_context, code)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AUTH_RATE_LIMIT_UNAVAILABLE"


def test_quinta_tentativa_ainda_aceita_o_codigo_correto(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()

    for _ in range(4):
        _verify(auth_http_context, _wrong_code(code))

    assert _verify(auth_http_context, code).status_code == 200


def test_codigo_invalido_expirado_e_usado_tem_erros_distintos(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()
    invalido = _verify(auth_http_context, _wrong_code(code))
    assert _verify(auth_http_context, code).status_code == 200
    usado = _verify(auth_http_context, code)

    _advance_past_resend_interval(auth_http_context)
    outro = auth_http_context.request_reset_code()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=600)
    expirado = _verify(auth_http_context, outro)

    codigos = [r.json()["error"]["code"] for r in (invalido, expirado, usado)]
    assert codigos == [
        PASSWORD_CODE_INVALID_CODE,
        PASSWORD_CODE_EXPIRED_CODE,
        PASSWORD_CODE_ALREADY_USED_CODE,
    ]


def test_verify_code_devolve_reset_token_de_dez_minutos(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()

    response = _verify(auth_http_context, code)
    body = response.json()

    assert response.status_code == 200
    assert body["success"] is True
    assert set(body["data"]) == {"resetToken", "expiresIn"}
    assert body["data"]["expiresIn"] == 600
    assert body["data"]["resetToken"] != code
    assert code not in response.text


def test_verify_code_para_email_inexistente_responde_codigo_invalido(auth_http_context) -> None:
    response = _verify(auth_http_context, "123456", email="ninguem@example.com")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_CODE_INVALID_CODE


def test_verify_code_sem_pedido_responde_codigo_invalido(auth_http_context) -> None:
    response = _verify(auth_http_context, "123456")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_CODE_INVALID_CODE


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "alice@example.com", "code": "12345"},
        {"email": "alice@example.com", "code": "1234567"},
        {"email": "alice@example.com", "code": "12a456"},
        {"email": "alice@example.com"},
        {"code": "123456"},
        {"email": "alice@example.com", "code": "123456", "extra": True},
    ],
    ids=["cinco-digitos", "sete-digitos", "letra", "sem-codigo", "sem-email", "campo-desconhecido"],
)
def test_verify_code_corpo_invalido_retorna_validation_error(auth_http_context, payload) -> None:
    response = auth_http_context.Client.post(VERIFY_CODE_PATH, json=payload)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_verify_code_falha_do_rate_limiter_retorna_503_sem_consumir_tentativa(
    auth_http_context,
) -> None:
    code = auth_http_context.request_reset_code()
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = (
        lambda: FailingRateLimiter()
    )

    response = _verify(auth_http_context, _wrong_code(code))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AUTH_RATE_LIMIT_UNAVAILABLE"
    (reset_request,) = auth_http_context.PasswordResetRequestRepository.list_by_user(
        auth_http_context.User.user_id
    )
    assert reset_request.code_attempt_count == 0


def test_fluxo_completo_revoga_todas_as_sessoes_e_refresh_tokens(auth_http_context) -> None:
    celular = auth_http_context.login(device_identifier="celular")
    tablet = auth_http_context.login(device_identifier="tablet")
    reset_token = auth_http_context.obtain_reset_token()

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": reset_token, "newPassword": "NovaSenha@123"},
    )

    assert response.status_code == 200
    for tokens in (celular, tablet):
        refresh = auth_http_context.Client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": tokens["refreshToken"]},
        )
        me = auth_http_context.Client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens['accessToken']}"},
        )
        assert refresh.status_code == 401
        assert me.status_code == 401


def test_auditoria_do_fluxo_nao_contem_codigo_nem_reset_token(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()
    _verify(auth_http_context, _wrong_code(code))
    response = _verify(auth_http_context, code)
    reset_token = response.json()["data"]["resetToken"]
    auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": reset_token, "newPassword": "NovaSenha@123"},
    )

    events = auth_http_context.AuditRepository.list_events()
    tipos = [event.event_type for event in events]

    assert AuditEventType.PASSWORD_RESET_CODE_VERIFIED in tipos
    assert AuditEventType.PASSWORD_RESET_DENIED in tipos
    assert AuditEventType.PASSWORD_RESET_SUCCEEDED in tipos
    for event in events:
        texto = repr(event.metadata) + repr(event.reason)
        assert code not in texto
        assert reset_token not in texto


@pytest.mark.parametrize("path", ["/password/reset/request", "/password/reset/confirm"])
def test_rotas_antigas_do_link_retornam_404(auth_http_context, path: str) -> None:
    response = auth_http_context.Client.post(
        f"/api/v1/auth{path}",
        json={"email": auth_http_context.User.email},
    )

    assert response.status_code == 404
