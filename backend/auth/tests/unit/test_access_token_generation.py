"""Unit tests for access token generation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

import pytest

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


def encode_segment(value: dict[str, object]) -> str:
    """Serializa um segmento JWT em base64url para montagem de cenarios invalidos."""

    raw_bytes = json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw_bytes).rstrip(b"=").decode("utf-8")


def build_signed_token(secret_key: str, header: dict[str, object], payload: dict[str, object]) -> str:
    """Monta um JWT assinado para cenarios de teste controlados."""

    encoded_header = encode_segment(header)
    encoded_payload = encode_segment(payload)
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = base64.urlsafe_b64encode(
        hmac.new(
            secret_key.encode("utf-8"),
            signing_input.encode("utf-8"),
            hashlib.sha256,
        ).digest()
    ).rstrip(b"=").decode("utf-8")
    return f"{signing_input}.{signature}"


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

        assert payload["sub"] == "user-001"

    def test_generate_access_token_sets_jwt_type_in_header(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")

        access_token = token_service.generate_access_token(build_user())

        header = decode_segment(access_token.split(".")[0])

        assert header["typ"] == "JWT"

    def test_generate_access_token_sets_hs256_algorithm_in_header(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")

        access_token = token_service.generate_access_token(build_user())

        header = decode_segment(access_token.split(".")[0])

        assert header["alg"] == "HS256"

    def test_generate_access_token_contains_user_id_in_sub_claim(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")
        user = build_user()

        access_token = token_service.generate_access_token(user)

        payload = decode_segment(access_token.split(".")[1])

        assert payload["sub"] == user.user_id

    def test_generate_access_token_contains_user_roles_in_roles_claim(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")
        user = build_user()

        access_token = token_service.generate_access_token(user)

        payload = decode_segment(access_token.split(".")[1])

        assert payload["roles"] == ["ADMIN"]

    def test_generate_access_token_contains_issued_at_claim(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")
        issued_at = datetime(2026, 4, 22, 10, 0, tzinfo=UTC)

        access_token = token_service.generate_access_token(
            build_user(),
            issued_at=issued_at,
        )

        payload = decode_segment(access_token.split(".")[1])

        assert payload["iat"] == int(issued_at.timestamp())

    def test_generate_access_token_uses_fifteen_minute_expiration_by_default(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")
        issued_at = datetime(2026, 4, 22, 10, 0, tzinfo=UTC)

        access_token = token_service.generate_access_token(
            build_user(),
            issued_at=issued_at,
        )

        payload = decode_segment(access_token.split(".")[1])

        assert payload["exp"] == int((issued_at + timedelta(minutes=15)).timestamp())

    def test_generate_access_token_signs_the_token_digitally(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")

        access_token = token_service.generate_access_token(build_user())

        header, payload, signature = access_token.split(".")
        signing_input = f"{header}.{payload}"
        expected_signature = base64.urlsafe_b64encode(
            hmac.new(
                b"sura-secret",
                signing_input.encode("utf-8"),
                hashlib.sha256,
        ).digest()
    ).rstrip(b"=").decode("utf-8")

        assert signature == expected_signature

    def test_generate_access_token_rejects_unsupported_signing_algorithm(self) -> None:
        token_service = JwtTokenService(
            secret_key="sura-secret",
            algorithm="RS256",
        )

        with pytest.raises(ValueError, match="HS256"):
            token_service.generate_access_token(build_user())

    @pytest.mark.skipif(
        not hasattr(JwtTokenService, "validate_access_token"),
        reason="JwtTokenService ainda nao expoe validacao publica do access token.",
    )
    def test_access_token_validation_rejects_an_expired_token(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")
        issued_at = datetime(2000, 1, 1, 0, 0, tzinfo=UTC)

        access_token = token_service.generate_access_token(
            build_user(),
            issued_at=issued_at,
        )

        with pytest.raises(ValueError):
            token_service.validate_access_token(access_token)

    @pytest.mark.skipif(
        not hasattr(JwtTokenService, "validate_access_token"),
        reason="JwtTokenService ainda nao expoe validacao publica do access token.",
    )
    def test_access_token_validation_rejects_a_token_missing_required_claims(self) -> None:
        token_service = JwtTokenService(secret_key="sura-secret")
        access_token = build_signed_token(
            secret_key="sura-secret",
            header={"alg": "HS256", "typ": "JWT"},
            payload={
                "sub": "user-001",
                "roles": ["ADMIN"],
            },
        )

        with pytest.raises(ValueError):
            token_service.validate_access_token(access_token)
