"""Access token RS256 nas requisicoes protegidas e publicacao da chave publica.

ADR-005 e TASK-AUTH-014. PENDENTE: a rota do JWK Set ainda nao consta do contrato de
Autenticacao e Acessos; estes testes fixam o comportamento proposto no PR.
"""

from __future__ import annotations

import logging

from auth_api.api.dependencies import get_service_signing_key_set, get_signing_key_set
from auth_api.application.signing_keys import SigningKeySet, generate_private_key
from auth_api.application.token_service import JwtTokenService
from auth_api.settings import AuthSettings

JWKS_PATH = "/api/v1/.well-known/jwks.json"
ME_PATH = "/api/v1/auth/me"


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _session_id(auth_http_context, access_token: str) -> str:
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None

    return payload["sessionId"]


def test_JwksPublicaAChaveQueVerificaOsTokensEmitidos(auth_http_context) -> None:
    response = auth_http_context.Client.get(JWKS_PATH)
    body = response.json()

    assert response.status_code == 200
    kids = [jwk["kid"] for jwk in body["keys"]]
    assert auth_http_context.TokenService.signing_keys.kid in kids


def test_JwksNaoExpoeNenhumDadoDaChavePrivada(auth_http_context) -> None:
    # Criterio 6 da TASK-AUTH-014: a chave privada nao aparece em resposta.
    body = auth_http_context.Client.get(JWKS_PATH).json()

    for jwk in body["keys"]:
        assert set(jwk) == {"kty", "use", "alg", "kid", "n", "e"}


def test_JwksPublicaAsChavesDoAccessTokenEDoTokenDeServico(auth_http_context) -> None:
    # SPEC-004, T014: as duas chaves, com `kid` distintos e so membros publicos.
    body = auth_http_context.Client.get(JWKS_PATH).json()
    kids = [jwk["kid"] for jwk in body["keys"]]
    access_kid = get_signing_key_set().kid
    service_kid = get_service_signing_key_set().kid

    assert access_kid in kids
    assert service_kid in kids
    assert access_kid != service_kid
    assert len(kids) == len(set(kids))
    for jwk in body["keys"]:
        assert set(jwk) == {"kty", "use", "alg", "kid", "n", "e"}
        assert not {"d", "p", "q", "dp", "dq", "qi"} & set(jwk)


def test_RequisicaoProtegidaAceitaTokenDaChaveVigente(auth_http_context) -> None:
    # Criterio 2 da TASK-AUTH-014.
    access_token = auth_http_context.login()["accessToken"]

    response = auth_http_context.Client.get(ME_PATH, headers=_bearer(access_token))

    assert response.status_code == 200


def test_RequisicaoProtegidaComTokenDeChaveNaoPublicadaRetorna401(auth_http_context) -> None:
    # Criterio 3 da TASK-AUTH-014: mesma sessao e mesmas claims, outra chave privada.
    access_token = auth_http_context.login()["accessToken"]
    session_id = _session_id(auth_http_context, access_token)
    emissor_estranho = JwtTokenService(
        settings=AuthSettings(),
        signing_keys=SigningKeySet(generate_private_key()),
    )
    token_estranho = emissor_estranho.generate_access_token(
        auth_http_context.User,
        session_id=session_id,
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    response = auth_http_context.Client.get(ME_PATH, headers=_bearer(token_estranho))
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert "PRIVATE" not in response.text


def test_JwksContinuaComAsChavesDoAccessTokenSeAChaveDeServicoFalhar(
    auth_http_context, monkeypatch, tmp_path, caplog
) -> None:
    # FR-004 da SPEC-004: a chave de servico mal configurada nao pode tirar do ar a
    # verificacao do access token pelos demais servicos.
    kids_do_access_token = [jwk["kid"] for jwk in get_signing_key_set().to_jwks()["keys"]]
    monkeypatch.setenv("SERVICE_TOKEN_PRIVATE_KEY_FILE", str(tmp_path / "inexistente.pem"))

    with caplog.at_level(logging.ERROR, logger="auth_api.api.routes.keys"):
        response = auth_http_context.Client.get(JWKS_PATH)

    assert response.status_code == 200
    assert [jwk["kid"] for jwk in response.json()["keys"]] == kids_do_access_token
    registros = [r for r in caplog.records if r.name == "auth_api.api.routes.keys"]
    assert len(registros) == 1
    assert registros[0].levelno == logging.ERROR
    assert getattr(registros[0], "reason", None) == "serviceKeysUnavailable"
    assert "BEGIN" not in caplog.text
