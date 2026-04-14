"""Testes unitários da emissão do access token JWT do RF-A02."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime

from backend.model.user import User, UserStatus
from backend.services.token_service import JwtTokenService


def decode_segment(segment: str) -> dict[str, object]:
    """Decodifica um segmento base64url de um JWT para inspeção em teste."""

    padding = "=" * (-len(segment) % 4)
    decoded_bytes = base64.urlsafe_b64decode(f"{segment}{padding}")
    return json.loads(decoded_bytes.decode("utf-8"))


class TestJwtTokenServiceGenerateAccessToken:
    """Cobre apenas o cenário de emissão do token nesta etapa."""

    def test_generate_access_token_returns_a_signed_hs256_jwt_with_minimal_payload(self) -> None:
        token_service = JwtTokenService(secret_key="jwt-secret")
        issued_at = datetime(2026, 4, 11, 12, 0, 0, tzinfo=UTC)
        user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-hash",
            status=UserStatus.ACTIVE,
            roles=("admin", "auditor"),
        )

        token = token_service.generate_access_token(user=user, issued_at=issued_at)

        header_segment, payload_segment, signature_segment = token.split(".")
        header = decode_segment(header_segment)
        payload = decode_segment(payload_segment)

        expected_signature = base64.urlsafe_b64encode(
            hmac.new(
                b"jwt-secret",
                f"{header_segment}.{payload_segment}".encode("utf-8"),
                hashlib.sha256,
            ).digest()
        ).rstrip(b"=").decode("utf-8")

        assert header == {
            "alg": "HS256",
            "typ": "JWT",
        }
        assert payload == {
            "sub": "user-001",
            "roles": ["admin", "auditor"],
            "iat": int(issued_at.timestamp()),
            "exp": int(issued_at.timestamp()) + 900,
        }
        assert signature_segment == expected_signature
