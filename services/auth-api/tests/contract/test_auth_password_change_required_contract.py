"""`passwordChangeRequired` no login e na renovacao (TASK-AUTH-036, ADR-026).

O valor e lido da propria sessao. Ate a TASK-AUTH-037 marcar a sessao no login com a senha
temporaria, nenhum login real abre sessao restrita; por isso o caso `true` marca a sessao
como a TASK-AUTH-037 fara.
"""

from __future__ import annotations

from datetime import timedelta
from functools import partial

from auth_api.api.dependencies import get_auth_service
from auth_api.main import app


def _refresh(auth_http_context, refresh_token: str):
    return auth_http_context.Client.post("/api/v1/auth/refresh", json={"refreshToken": refresh_token})


def _marcar_sessoes_abertas_com_senha_temporaria(monkeypatch) -> None:
    auth_service = app.dependency_overrides[get_auth_service]()
    monkeypatch.setattr(
        auth_service,
        "_build_session",
        partial(auth_service._build_session, password_change_required=True),
    )


def test_LoginComSenhaDefinitivaDevolveFalse(auth_http_context) -> None:
    data = auth_http_context.login()

    assert data["passwordChangeRequired"] is False


def test_RenovacaoDeSessaoNaoRestritaDevolveFalse(auth_http_context) -> None:
    refresh_token = auth_http_context.login()["refreshToken"]

    response = _refresh(auth_http_context, refresh_token)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["passwordChangeRequired"] is False
    # A renovacao continua sem `user`, conforme o contrato.
    assert "user" not in data


def test_SessaoRestritaDevolveTrueNoLoginENaRenovacao(auth_http_context, monkeypatch) -> None:
    _marcar_sessoes_abertas_com_senha_temporaria(monkeypatch)

    login = auth_http_context.login()
    renewal = _refresh(auth_http_context, login["refreshToken"])

    assert login["passwordChangeRequired"] is True
    assert renewal.status_code == 200
    assert renewal.json()["data"]["passwordChangeRequired"] is True


def test_SessaoSucessoraDaRestritaContinuaRestrita(auth_http_context, monkeypatch) -> None:
    _marcar_sessoes_abertas_com_senha_temporaria(monkeypatch)
    login = auth_http_context.login()
    # A sessao vence por inatividade; a renovacao cria a sucessora (ADR-005).
    auth_http_context.Clock.CurrentTime += timedelta(seconds=1801)

    renewal = _refresh(auth_http_context, login["refreshToken"])

    assert renewal.status_code == 200
    assert renewal.json()["data"]["passwordChangeRequired"] is True


def test_CampoNuncaFaltaNemVemNulo(auth_http_context) -> None:
    login = auth_http_context.login()
    renewal = _refresh(auth_http_context, login["refreshToken"]).json()["data"]

    for data in (login, renewal):
        assert isinstance(data["passwordChangeRequired"], bool)
