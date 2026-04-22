"""Unit tests for access token generation."""

from __future__ import annotations

import base64
import json

from backend.auth.domain.entities import User
from backend.auth.infrastructure.security import JwtTokenService


def build_user() -> User:
    """Cria um usuario minimo para os cenarios de geracao de token."""

    return User(
        user_id="user-001",
        email="user@sura.com",
        password_hash="stored-password-hash",
        roles=("ADMIN",),
    )


def decode_segment(segment: str) -> dict[str, object]:
    """Decodifica um segmento JWT em JSON para validacao do teste."""

    padding = "=" * (-len(segment) % 4)
    raw_bytes = base64.urlsafe_b64decode(f"{segment}{padding}".encode("utf-8"))
    return json.loads(raw_bytes.decode("utf-8"))


class TestAccessTokenGeneration:
    """Valida o contrato basico de geracao do access token do RF-A02."""

    def test_generate_access_token_returns_a_valid_jwt_token(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")

        access_token = token_service.generate_access_token(build_user())

        assert isinstance(access_token, str)
        assert access_token

        segments = access_token.split(".")
        assert len(segments) == 3
        assert all(segments)

        header = decode_segment(segments[0])
        payload = decode_segment(segments[1])

        assert header["typ"] == "JWT"
        assert header["alg"] == "HS256"
        assert payload["sub"] == "user-001"
