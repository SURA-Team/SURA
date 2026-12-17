"""Contrato do bloqueio por identidade no `login` (SPEC-003, US1, T009).

Conferido contra o contrato de Autenticacao e Acessos: 401 `AUTH_LOGIN_FAILED` nas
recusas, 429 `AUTH_RATE_LIMIT_EXCEEDED` com `Retry-After` no bloqueio e 503
`AUTH_RATE_LIMIT_UNAVAILABLE` sem o armazenamento do bloqueio.
"""

from __future__ import annotations

from datetime import timedelta

from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError
from auth_api.domain.audit import AuditEventType

LOGIN_URL = "/api/v1/auth/login"
INEXISTENTE = "nao-existe@example.com"


def _post_login(context, email: str, password: str = "senha-segura"):
    return context.Client.post(
        LOGIN_URL,
        json={"email": email, "password": password, "deviceIdentifier": "dispositivo-teste"},
    )


def _errar(context, email: str, vezes: int) -> list:
    context.PasswordService.VerificationResult = False
    respostas = [_post_login(context, email, "senha-errada") for _ in range(vezes)]
    context.PasswordService.VerificationResult = True

    return respostas


def test_Cenario1QuatroRecusasSeguem401(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context

    for response in _errar(context, context.User.email, 4):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"

    assert _post_login(context, context.User.email).status_code == 200


def test_Cenario2SextaTentativaComSenhaCorretaE429SemConferirASenha(
    auth_http_lockout_context,
) -> None:
    context = auth_http_lockout_context
    quinta = _errar(context, context.User.email, 5)[-1]
    chamadas_antes = context.PasswordService.VerificationCalls

    response = _post_login(context, context.User.email)

    assert quinta.status_code == 401
    assert response.status_code == 429
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert 1 <= int(response.headers["Retry-After"]) <= 300
    assert context.PasswordService.VerificationCalls == chamadas_antes


def test_Cenario5EmailInexistenteTemAMesmaResposta(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context

    existentes = [*_errar(context, context.User.email, 5), _post_login(context, context.User.email)]
    inexistentes = [*_errar(context, INEXISTENTE, 5), _post_login(context, INEXISTENTE)]

    for existente, inexistente in zip(existentes, inexistentes, strict=True):
        assert existente.status_code == inexistente.status_code
        assert existente.json() == inexistente.json()
        assert existente.headers.get("Retry-After") == inexistente.headers.get("Retry-After")


def test_Cenario4FimDoBloqueioZeraAContagem(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _errar(context, context.User.email, 5)

    context.Clock.CurrentTime += timedelta(seconds=301)

    # Depois do fim, a contagem recomeca: mais 4 recusas ainda nao bloqueiam.
    for response in _errar(context, context.User.email, 4):
        assert response.status_code == 401

    assert _post_login(context, context.User.email).status_code == 200


def test_Cenario6SucessoZeraAContagem(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _errar(context, context.User.email, 4)

    assert _post_login(context, context.User.email).status_code == 200

    for response in _errar(context, context.User.email, 4):
        assert response.status_code == 401

    assert _post_login(context, context.User.email).status_code == 200


def test_Cenario7QuinzeMinutosSemFalhaZeramAContagem(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _errar(context, context.User.email, 4)

    context.Clock.CurrentTime += timedelta(seconds=901)

    assert _errar(context, context.User.email, 1)[0].status_code == 401
    assert _post_login(context, context.User.email).status_code == 200


def test_MaiusculasEEspacosContamComoAMesmaIdentidade(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    variacoes = ["Alice@Example.com", " alice@example.com", "ALICE@EXAMPLE.COM ", "alice@example.com"]

    for email in variacoes:
        _errar(context, email, 1)

    _errar(context, "  aLiCe@example.COM", 1)

    assert _post_login(context, context.User.email).status_code == 429


def test_BloqueioIndisponivelE503SemTentarACredencial(auth_http_lockout_context, monkeypatch) -> None:
    context = auth_http_lockout_context

    def reserve_indisponivel(fp: str):
        del fp
        raise LoginLockoutUnavailableError("indisponivel em teste")

    monkeypatch.setattr(context.LoginLockout, "reserve", reserve_indisponivel)

    response = _post_login(context, context.User.email)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AUTH_RATE_LIMIT_UNAVAILABLE"
    assert context.PasswordService.VerificationCalls == 0


def test_RecusaPeloBloqueioGravaLoginFailedComReasonBlocked(auth_http_lockout_context) -> None:
    context = auth_http_lockout_context
    _errar(context, context.User.email, 5)

    _post_login(context, context.User.email)

    eventos = context.AuditRepository.list_events()
    assert eventos[-1].event_type == AuditEventType.LOGIN_FAILED
    assert eventos[-1].reason == "blocked"
