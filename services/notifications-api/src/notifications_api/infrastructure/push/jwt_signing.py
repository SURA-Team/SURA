"""Assinatura dos JWT do FCM (RS256) e do APNs (ES256) com `cryptography` (D8).

Sem SDK do Firebase nem `google-auth`: o JWT e pequeno, e `cryptography` ja vem do
`sura-common`. As chaves vem das variaveis de ambiente e nunca vao a log.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

ES256_COORDINATE_BYTES = 32


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _signing_input(header: dict[str, Any], claims: dict[str, Any]) -> bytes:
    encoded_header = b64url(json.dumps(header, separators=(",", ":")).encode())
    encoded_claims = b64url(json.dumps(claims, separators=(",", ":")).encode())
    return f"{encoded_header}.{encoded_claims}".encode("ascii")


def sign_rs256(private_key_pem: str, claims: dict[str, Any]) -> str:
    """JWT RS256 da conta de servico do Firebase (pedido do token OAuth do FCM)."""

    key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise TypeError("A chave do FCM deve ser RSA.")
    signing_input = _signing_input({"alg": "RS256", "typ": "JWT"}, claims)
    signature = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{signing_input.decode('ascii')}.{b64url(signature)}"


def sign_es256(private_key_pem: str, key_id: str, claims: dict[str, Any]) -> str:
    """JWT ES256 do APNs (token do provedor), com a assinatura em `r || s` (RFC 7518)."""

    key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
    if not isinstance(key, ec.EllipticCurvePrivateKey):
        raise TypeError("A chave do APNs deve ser de curva eliptica (P-256).")
    signing_input = _signing_input({"alg": "ES256", "kid": key_id}, claims)
    der = key.sign(signing_input, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    raw = r.to_bytes(ES256_COORDINATE_BYTES, "big") + s.to_bytes(ES256_COORDINATE_BYTES, "big")
    return f"{signing_input.decode('ascii')}.{b64url(raw)}"
