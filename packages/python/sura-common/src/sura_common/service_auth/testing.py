"""Apoio aos testes das rotas internas: emite tokens de servico com uma chave de teste.

A emissao de verdade e da Auth API (ADR-031). Este modulo so existe para os testes dos
servicos de destino e nao deve ser importado pelo codigo de producao.
"""

from __future__ import annotations

import base64
import hashlib
import json
import time
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from sura_common.service_auth.verifier import (
    SERVICE_TOKEN_ALGORITHM,
    SERVICE_TOKEN_USE,
    SERVICE_TOKEN_USE_CLAIM,
)


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_uint(value: int) -> str:
    return _b64url(value.to_bytes((value.bit_length() + 7) // 8, "big"))


class ServiceTokenIssuer:
    """Par de chaves de teste que assina tokens de servico e publica o JWK Set."""

    def __init__(self, *, issuer: str = "sura-auth-api") -> None:
        self._private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.issuer = issuer
        numbers = self._private_key.public_key().public_numbers()
        self._jwk = {"kty": "RSA", "n": _b64url_uint(numbers.n), "e": _b64url_uint(numbers.e)}
        canonical = json.dumps(self._jwk, separators=(",", ":"), sort_keys=True).encode()
        self.kid = _b64url(hashlib.sha256(canonical).digest())

    def jwks(self) -> dict[str, list[dict[str, str]]]:
        return {"keys": [{**self._jwk, "kid": self.kid, "use": "sig", "alg": "RS256"}]}

    def issue(
        self,
        *,
        caller: str,
        audience: str,
        expires_in: float = 900,
        **claim_overrides: Any,
    ) -> str:
        """Token valido por padrao; `claim_overrides` troca ou remove (None) uma claim."""

        now = time.time()
        claims: dict[str, Any] = {
            "iss": self.issuer,
            "aud": audience,
            "sub": caller,
            SERVICE_TOKEN_USE_CLAIM: SERVICE_TOKEN_USE,
            "iat": int(now),
            "exp": int(now + expires_in),
        }
        claims.update(claim_overrides)
        claims = {name: value for name, value in claims.items() if value is not None}

        header = {"alg": SERVICE_TOKEN_ALGORITHM, "typ": "JWT", "kid": self.kid}
        signing_input = ".".join(
            _b64url(json.dumps(part, separators=(",", ":")).encode()) for part in (header, claims)
        )
        signature = self._private_key.sign(
            signing_input.encode("ascii"), padding.PKCS1v15(), hashes.SHA256()
        )

        return f"{signing_input}.{_b64url(signature)}"
