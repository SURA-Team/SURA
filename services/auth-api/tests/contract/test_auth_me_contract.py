from __future__ import annotations

from datetime import timedelta

import pytest

from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _tamper_token(token: str) -> str:
    replacement = "A" if token[-1] != "A" else "B"

    return f"{token[:-1]}{replacement}"


def _access_payload(auth_http_context, access_token: str) -> dict:
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None

    return payload


def _session_id_from_access_token(auth_http_context, access_token: str) -> str:
    payload = _access_payload(auth_http_context, access_token)
    session_id = payload["session_id"]

    assert isinstance(session_id, str)

    return session_id


def _assert_auth_me_unauthorized(auth_http_context, headers: dict[str, str] | None = None) -> None:
    response = auth_http_context.Client.get("/auth/me", headers=headers or {})
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_auth_me_com_access_token_valido_retorna_contexto_pascal_case(auth_http_context) -> None:
    login_data = auth_http_context.login()
    access_token = login_data["accessToken"]
    session_id = _session_id_from_access_token(auth_http_context, access_token)

    response = auth_http_context.Client.get("/auth/me", headers=_bearer(access_token))

    body = response.json()
    data = body["data"]

    assert response.status_code == 200
    assert body["success"] is True
    assert data["User"]["Id"] == auth_http_context.User.user_id
    assert data["User"]["Roles"] == ["OPERADOR"]
    # Somente a janela de sessao segue o contrato da TASK-AUTH-015; os demais nomes
    # continuam em PascalCase ate a TASK-AUTH-023.
    assert data["Session"]["SessionId"] == session_id
    assert data["Session"]["sessionInactivityTimeout"] == 1800
    assert data["Session"]["sessionAbsoluteTimeout"] == 43200
    assert "accessToken" not in data
    assert "RefreshToken" not in data

    for campo_descontinuado in (
        "SessionExpiresAt",
        "SessionExpiresIn",
        "ActivityPromptAfter",
        "RequiresActivityConfirmation",
    ):
        assert campo_descontinuado not in data["Session"]


def test_auth_me_com_access_token_do_refresh_preserva_roles(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert refresh_response.status_code == 200

    refresh_data = refresh_response.json()["data"]
    me_response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(refresh_data["accessToken"]),
    )
    me_data = me_response.json()["data"]

    assert me_response.status_code == 200
    assert me_data["User"]["Id"] == auth_http_context.User.user_id
    assert me_data["User"]["Roles"] == ["OPERADOR"]


def test_auth_me_apos_refresh_preserva_roles_com_auth_service_recriado_por_request(
    auth_http_request_scoped_context,
) -> None:
    login_data = auth_http_request_scoped_context.login()
    access_me_response = auth_http_request_scoped_context.Client.get(
        "/auth/me",
        headers=_bearer(login_data["accessToken"]),
    )

    assert access_me_response.status_code == 200
    assert access_me_response.json()["data"]["User"]["Roles"] == ["OPERADOR"]

    auth_http_request_scoped_context.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_request_scoped_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert refresh_response.status_code == 200

    refresh_data = refresh_response.json()["data"]
    refreshed_me_response = auth_http_request_scoped_context.Client.get(
        "/auth/me",
        headers=_bearer(refresh_data["accessToken"]),
    )
    refreshed_me_data = refreshed_me_response.json()["data"]

    assert refreshed_me_response.status_code == 200
    assert refreshed_me_data["User"]["Id"] == auth_http_request_scoped_context.User.user_id
    assert refreshed_me_data["User"]["Roles"] == ["OPERADOR"]


def test_auth_me_apos_refresh_nao_inventa_roles_com_auth_service_recriado_por_request(
    auth_http_request_scoped_context_without_roles,
) -> None:
    login_data = auth_http_request_scoped_context_without_roles.login()
    auth_http_request_scoped_context_without_roles.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_request_scoped_context_without_roles.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert refresh_response.status_code == 200

    refresh_data = refresh_response.json()["data"]
    me_response = auth_http_request_scoped_context_without_roles.Client.get(
        "/auth/me",
        headers=_bearer(refresh_data["accessToken"]),
    )

    assert me_response.status_code == 200
    assert me_response.json()["data"]["User"]["Roles"] == []


@pytest.mark.parametrize(
    "Headers",
    [
        {},
        {"Authorization": "access-token-sem-bearer"},
        {"Authorization": "Bearer "},
    ],
)
def test_auth_me_rejeita_authorization_ausente_invalido_ou_bearer_vazio(
    auth_http_context,
    Headers: dict[str, str],
) -> None:
    _assert_auth_me_unauthorized(auth_http_context, Headers)


def test_auth_me_rejeita_access_token_expirado(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=901)

    _assert_auth_me_unauthorized(auth_http_context, _bearer(login_data["accessToken"]))


def test_auth_me_rejeita_access_token_com_assinatura_invalida(auth_http_context) -> None:
    login_data = auth_http_context.login()

    _assert_auth_me_unauthorized(
        auth_http_context,
        _bearer(_tamper_token(login_data["accessToken"])),
    )


def test_auth_me_rejeita_refresh_token_usado_como_bearer(auth_http_context) -> None:
    login_data = auth_http_context.login()

    _assert_auth_me_unauthorized(auth_http_context, _bearer(login_data["refreshToken"]))


def test_auth_me_rejeita_access_token_com_session_id_inexistente(auth_http_context) -> None:
    login_data = auth_http_context.login()
    access_token = auth_http_context.TokenService.generate_access_token(
        auth_http_context.User,
        session_id="session-inexistente",
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    assert access_token != login_data["accessToken"]

    _assert_auth_me_unauthorized(auth_http_context, _bearer(access_token))


def test_auth_me_rejeita_access_token_sem_session_id(auth_http_context) -> None:
    access_token = auth_http_context.TokenService.generate_access_token(
        auth_http_context.User,
        session_id=None,
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    _assert_auth_me_unauthorized(auth_http_context, _bearer(access_token))


def _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id: str) -> str:
    """Emite um access token recem-assinado para a mesma sessao.

    O access token dura 900 s e a janela de inatividade, 1800 s. Sem isto, um 401
    poderia vir do JWT expirado em vez da sessao, e o teste nao provaria a politica.
    """

    return auth_http_context.TokenService.generate_access_token(
        auth_http_context.User,
        session_id=session_id,
        issued_at=auth_http_context.Clock.CurrentTime,
    )


def test_auth_me_registra_ultima_atividade_apos_resposta_bem_sucedida(auth_http_context) -> None:
    # Criterio 1 da TASK-AUTH-015, no nivel HTTP.
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    atividade_do_login = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    response = auth_http_context.Client.get("/auth/me", headers=_bearer(login_data["accessToken"]))
    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert response.status_code == 200
    assert session.last_activity_at == auth_http_context.Clock.CurrentTime
    assert session.last_activity_at > atividade_do_login
    # A atividade nao desloca o inicio nem o teto absoluto.
    assert session.started_at == atividade_do_login
    assert session.expires_at == atividade_do_login + timedelta(seconds=43200)


def test_auth_me_nao_registra_atividade_quando_a_autenticacao_falha(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    atividade_antes = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    _assert_auth_me_unauthorized(auth_http_context, {})

    assert (
        auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
        == atividade_antes
    )


def test_auth_me_rejeita_sessao_inativa_mesmo_com_access_token_valido(auth_http_context) -> None:
    # Criterio 2: exatamente 1800 s sem atividade, com access token recem-emitido.
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    auth_http_context.Clock.CurrentTime += timedelta(seconds=1800)
    fresh_access_token = _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id)

    # O token apresentado e indiscutivelmente valido: quem recusa e a sessao.
    assert (
        auth_http_context.TokenService.validate_access_token(
            fresh_access_token,
            current_time=auth_http_context.Clock.CurrentTime,
        )
        is not None
    )

    _assert_auth_me_unauthorized(auth_http_context, _bearer(fresh_access_token))

    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert session is not None
    assert session.status == SessionStatus.EXPIRED


def test_auth_me_aceita_sessao_um_segundo_antes_da_inatividade(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    auth_http_context.Clock.CurrentTime += timedelta(seconds=1799)
    fresh_access_token = _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id)

    response = auth_http_context.Client.get("/auth/me", headers=_bearer(fresh_access_token))

    assert response.status_code == 200
    assert auth_http_context.SessionRepository.get_by_id(session_id).status == SessionStatus.ACTIVE


def test_auth_me_com_uso_a_cada_vinte_minutos_mantem_a_sessao_viva(auth_http_context) -> None:
    # Criterio 3: 1200 s excede o TTL de 900 s do access token, entao cada etapa emite
    # um token novo para a MESMA sessao. Isso isola a politica de sessao sem inventar
    # renovacao automatica de JWT no produto.
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])

    for _ in range(35):
        auth_http_context.Clock.CurrentTime += timedelta(seconds=1200)
        token = _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id)
        response = auth_http_context.Client.get("/auth/me", headers=_bearer(token))
        session = auth_http_context.SessionRepository.get_by_id(session_id)

        assert response.status_code == 200
        assert session.last_activity_at == auth_http_context.Clock.CurrentTime

    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert session.status == SessionStatus.ACTIVE
    assert session.expires_at == session.started_at + timedelta(seconds=43200)


def test_auth_me_encerra_a_sessao_no_teto_absoluto_mesmo_sob_uso_continuo(auth_http_context) -> None:
    # Criterio 4: com atividade a 10 s de distancia, 43199 s ainda autentica e
    # 43200 s nao autentica mais.
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    started_at = auth_http_context.SessionRepository.get_by_id(session_id).started_at

    # Uso continuo ate perto do teto, para que a sessao nunca morra por inatividade.
    for segundos in range(1200, 43200, 1200):
        auth_http_context.Clock.CurrentTime = started_at + timedelta(seconds=segundos)
        token = _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id)

        assert auth_http_context.Client.get("/auth/me", headers=_bearer(token)).status_code == 200

    auth_http_context.Clock.CurrentTime = started_at + timedelta(seconds=43199)
    token_na_vespera = _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id)

    assert (
        auth_http_context.Client.get("/auth/me", headers=_bearer(token_na_vespera)).status_code
        == 200
    )

    auth_http_context.Clock.CurrentTime = started_at + timedelta(seconds=43200)
    token_no_teto = _access_token_novo_para_a_mesma_sessao(auth_http_context, session_id)

    _assert_auth_me_unauthorized(auth_http_context, _bearer(token_no_teto))

    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert session.status == SessionStatus.EXPIRED
    # A atividade estava recente: quem encerrou foi o teto, nao a inatividade.
    assert session.last_activity_at == started_at + timedelta(seconds=43199)


@pytest.mark.parametrize(
    "Status",
    [SessionStatus.REVOKED, SessionStatus.COMPROMISED, SessionStatus.LOGGED_OUT],
)
def test_auth_me_rejeita_sessao_revogada_comprometida_ou_em_logout(
    auth_http_context,
    Status: SessionStatus,
) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert session is not None

    if Status == SessionStatus.REVOKED:
        session.revoke(at=auth_http_context.Clock.CurrentTime, reason="teste")
    elif Status == SessionStatus.COMPROMISED:
        session.mark_compromised(at=auth_http_context.Clock.CurrentTime, reason="teste")
    else:
        session.mark_logged_out(at=auth_http_context.Clock.CurrentTime, reason="teste")

    auth_http_context.SessionRepository.save(session)

    _assert_auth_me_unauthorized(auth_http_context, _bearer(login_data["accessToken"]))


def test_auth_me_rejeita_user_id_divergente_da_sessao(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    usuario_divergente = User(
        user_id="user-002",
        email="bob@example.com",
        password_hash="hashed-password",
        roles=("OPERADOR",),
    )
    access_token = auth_http_context.TokenService.generate_access_token(
        usuario_divergente,
        session_id=session_id,
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    _assert_auth_me_unauthorized(auth_http_context, _bearer(access_token))


def test_regressoes_parte8_preservam_refresh_e_health(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    session_started_at = auth_http_context.SessionRepository.get_by_id(session_id).started_at
    refresh_token = login_data["refreshToken"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": refresh_token},
    )
    refresh_data = refresh_response.json()["data"]

    assert refresh_response.status_code == 200
    assert refresh_data["accessToken"]
    assert refresh_data["refreshToken"]
    assert refresh_data["refreshToken"] != refresh_token
    assert refresh_data["sessionInactivityTimeout"] == 1800
    assert refresh_data["sessionAbsoluteTimeout"] == 43200

    current_refresh_token = refresh_data["refreshToken"]
    refresh_hash = auth_http_context.TokenService.hash_refresh_token(current_refresh_token)
    refresh_record_after = auth_http_context.RefreshTokenRepository.find_by_hash(refresh_hash)
    session_after_refresh = auth_http_context.SessionRepository.get_by_id(session_id)
    health_response = auth_http_context.Client.get("/health")

    assert refresh_record_after is not None
    assert refresh_record_after.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_after.replaced_by_token_id is None
    assert refresh_record_after.session_id == session_id
    # A renovacao sobre sessao ativa mantem a sessao, renova a inatividade e nao
    # desloca o teto absoluto.
    assert session_after_refresh.started_at == session_started_at
    assert session_after_refresh.last_activity_at == auth_http_context.Clock.CurrentTime
    assert health_response.status_code == 200
