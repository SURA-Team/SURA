"""Implementação concreta de emissão de token JWT.

Embora tenha surgido por conta do RF-A02, o serviço já está posicionado na
infraestrutura do módulo `auth` porque trata de um detalhe técnico de
segurança e assinatura.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

from backend.auth.domain.entities.user import User


class JwtTokenService:
    """Emite access tokens JWT assinados com HS256."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_ttl_minutes: int = 15,
    ) -> None:
        self._secret_key = secret_key.encode("utf-8")
        self._algorithm = algorithm
        self._access_token_ttl_minutes = access_token_ttl_minutes

    def generate_access_token(self, user: User, issued_at: datetime | None = None) -> str:
        """Gera um JWT com claims mínimas para autorização.

        O payload contém apenas os dados necessários para autorização básica,
        mantendo o token enxuto e alinhado ao desenho atual do projeto.
        """

        current_time = issued_at or datetime.now(UTC)
        expiration_time = current_time + timedelta(minutes=self._access_token_ttl_minutes)

        header = {
            "alg": self._algorithm,
            "typ": "JWT",
        }
        payload = {
            "sub": user.user_id,
            "roles": list(user.roles),
            "iat": int(current_time.timestamp()),
            "exp": int(expiration_time.timestamp()),
        }

        encoded_header = self._encode_segment(header)
        encoded_payload = self._encode_segment(payload)
        signing_input = f"{encoded_header}.{encoded_payload}"
        signature = self._sign(signing_input)

        return f"{signing_input}.{signature}"

    def _encode_segment(self, value: dict[str, object]) -> str:
        """Serializa um segmento JWT em JSON compacto + base64url."""

        raw_bytes = json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")
        return base64.urlsafe_b64encode(raw_bytes).rstrip(b"=").decode("utf-8")

    def _sign(self, signing_input: str) -> str:
        """Assina o conteúdo do token usando HMAC SHA-256."""

        if self._algorithm != "HS256":
            raise ValueError("Apenas HS256 é suportado nesta etapa do RF-A02.")

        signature = hmac.new(
            self._secret_key,
            signing_input.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        return base64.urlsafe_b64encode(signature).rstrip(b"=").decode("utf-8")
