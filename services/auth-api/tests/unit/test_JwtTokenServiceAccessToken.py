from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User
from auth_api.settings import AuthSettings


def CriarUsuario(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
) -> User:
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        roles=("operador",),
    )


def DecodificarPayloadJwt(Token: str) -> dict[str, Any]:
    payload_segment = Token.split(".")[1]
    padded_payload_segment = payload_segment + "=" * (-len(payload_segment) % 4)
    payload_bytes = base64.urlsafe_b64decode(padded_payload_segment.encode("utf-8"))
    payload = json.loads(payload_bytes.decode("utf-8"))

    assert isinstance(payload, dict)

    return payload


def test_GenerateAccessTokenUsaExpiracaoDeQuinzeMinutos() -> None:
    usuario = CriarUsuario()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService()

    access_token = token_service.generate_access_token(
        usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    payload = DecodificarPayloadJwt(access_token)

    assert payload["exp"] - payload["iat"] == 900


def test_GenerateAccessTokenIncluiUsuarioSessaoRolesETipo() -> None:
    usuario = CriarUsuario()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService()

    access_token = token_service.generate_access_token(
        usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    payload = DecodificarPayloadJwt(access_token)

    assert payload["sub"] == usuario.user_id
    assert payload["user_id"] == usuario.user_id
    assert payload["session_id"] == "session-001"
    assert payload["roles"] == ["operador"]
    assert payload["token_type"] == "access"


def test_ValidateAccessTokenUsaJwtSecretENaoRefreshSecret() -> None:
    usuario = CriarUsuario()
    settings = AuthSettings(jwt_secret="jwt-secret", refresh_secret="refresh-secret")
    token_service = JwtTokenService(settings=settings)
    access_token = token_service.generate_access_token(usuario, session_id="session-001")

    servico_com_jwt_errado = JwtTokenService(
        settings=AuthSettings(jwt_secret="jwt-errado", refresh_secret="refresh-secret")
    )
    servico_com_refresh_errado = JwtTokenService(
        settings=AuthSettings(jwt_secret="jwt-secret", refresh_secret="refresh-errado")
    )

    assert servico_com_jwt_errado.validate_access_token(access_token) is None
    assert servico_com_refresh_errado.validate_access_token(access_token) is not None


def test_ValidateAccessTokenRejeitaTokenExpirado() -> None:
    usuario = CriarUsuario()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService()
    access_token = token_service.generate_access_token(
        usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    payload = token_service.validate_access_token(
        access_token,
        current_time=instante_de_emissao + timedelta(seconds=901),
    )

    assert payload is None


def test_ValidateAccessTokenRejeitaRefreshToken() -> None:
    usuario = CriarUsuario()
    token_service = JwtTokenService()
    refresh_token = token_service.generate_refresh_token(usuario, session_id="session-001")

    assert token_service.validate_access_token(refresh_token) is None


def test_ValidateAccessTokenRejeitaUsuarioOuSessaoDivergente() -> None:
    usuario = CriarUsuario()
    token_service = JwtTokenService()
    access_token = token_service.generate_access_token(usuario, session_id="session-001")

    assert token_service.validate_access_token(access_token, user_id="user-002") is None
    assert token_service.validate_access_token(access_token, session_id="session-002") is None
    assert (
        token_service.validate_access_token(
            access_token,
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is not None
    )
