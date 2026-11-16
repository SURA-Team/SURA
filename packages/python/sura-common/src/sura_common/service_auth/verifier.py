"""Verificacao do token de servico (ADR-031, TASK-USER-034).

O token de servico e um JWT RS256 emitido pela Auth API. O servico de destino o confere
com a chave publica do JWK Set da Auth API, escolhida pelo `kid`, sem segredo
compartilhado. As claims conferidas sao:

- `iss`: a Auth API;
- `aud`: o servico de destino. Um token emitido para um servico nao vale em outro;
- `exp`: a validade;
- `tokenUse`: `service`. Impede que um access token de usuario, cuja chave fica no mesmo
  JWK Set, seja aceito como token de servico;
- `sub`: o identificador do servico chamador, o mesmo de `x-sura-consumidor`.

A autorizacao do servico em cada rota (a lista `x-sura-consumidor`) fica com quem chama
`verify`: aqui so se decide se o token e autentico.
"""

from __future__ import annotations

import base64
import binascii
import json
import time
from collections.abc import Callable, Mapping
from threading import Lock
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

SERVICE_TOKEN_ALGORITHM = "RS256"
SERVICE_TOKEN_USE_CLAIM = "tokenUse"
SERVICE_TOKEN_USE = "service"
MIN_RSA_KEY_SIZE_BITS = 2048
DEFAULT_JWKS_CACHE_SECONDS = 300.0
# Um `kid` desconhecido forca a releitura do JWK Set (rotacao de chave), mas nao mais de
# uma vez neste intervalo, para que tokens forjados nao virem chamadas a Auth API.
DEFAULT_JWKS_MIN_REFRESH_SECONDS = 10.0


class ServiceTokenError(Exception):
    """Token de servico ausente, malformado, expirado ou de outro destino (HTTP 401)."""


class ServiceKeysUnavailableError(Exception):
    """Nao foi possivel obter as chaves publicas para conferir o token."""


class ServiceTokenVerifier:
    """Confere o token de servico e devolve o identificador do servico chamador."""

    def __init__(
        self,
        *,
        fetch_jwks: Callable[[], Mapping[str, Any]],
        issuer: str,
        audience: str,
        clock: Callable[[], float] = time.time,
        cache_seconds: float = DEFAULT_JWKS_CACHE_SECONDS,
        min_refresh_seconds: float = DEFAULT_JWKS_MIN_REFRESH_SECONDS,
    ) -> None:
        self._fetch_jwks = fetch_jwks
        self._issuer = issuer
        self._audience = audience
        self._clock = clock
        self._cache_seconds = cache_seconds
        self._min_refresh_seconds = min_refresh_seconds
        self._keys: dict[str, rsa.RSAPublicKey] = {}
        self._loaded_at: float | None = None
        self._lock = Lock()

    def verify(self, token: str) -> str:
        """Devolve o servico chamador (`sub`) ou levanta `ServiceTokenError`."""

        header_segment, payload_segment, signature_segment = _split(token)
        header = _decode_json(header_segment)
        kid = header.get("kid")

        if header.get("alg") != SERVICE_TOKEN_ALGORITHM or not isinstance(kid, str) or not kid:
            raise ServiceTokenError

        public_key = self._public_key(kid)
        signing_input = f"{header_segment}.{payload_segment}".encode("ascii")

        try:
            public_key.verify(
                _b64url_decode(signature_segment),
                signing_input,
                padding.PKCS1v15(),
                hashes.SHA256(),
            )
        except InvalidSignature:
            raise ServiceTokenError from None

        payload = _decode_json(payload_segment)
        caller = payload.get("sub")
        expires_at = payload.get("exp")

        if (
            payload.get("iss") != self._issuer
            or not _audience_matches(payload.get("aud"), self._audience)
            or payload.get(SERVICE_TOKEN_USE_CLAIM) != SERVICE_TOKEN_USE
            or not isinstance(caller, str)
            or not caller
            or isinstance(expires_at, bool)
            or not isinstance(expires_at, int | float)
            or expires_at <= self._clock()
        ):
            raise ServiceTokenError

        return caller

    def _public_key(self, kid: str) -> rsa.RSAPublicKey:
        with self._lock:
            now = self._clock()
            expired = self._loaded_at is None or now - self._loaded_at >= self._cache_seconds
            can_refresh = (
                self._loaded_at is None or now - self._loaded_at >= self._min_refresh_seconds
            )

            if expired or (kid not in self._keys and can_refresh):
                self._reload(now)

            public_key = self._keys.get(kid)

        if public_key is None:
            raise ServiceTokenError

        return public_key

    def _reload(self, now: float) -> None:
        try:
            jwks = self._fetch_jwks()
        except Exception as exc:
            # Com chaves ja lidas, a falha da Auth API nao derruba as chamadas internas:
            # as chaves anteriores continuam valendo ate a proxima leitura.
            if self._keys:
                self._loaded_at = now
                return

            raise ServiceKeysUnavailableError from exc

        self._keys = _parse_jwks(jwks)
        self._loaded_at = now


def _split(token: str) -> tuple[str, str, str]:
    # Um JWT e sempre ASCII; outro caractere levaria a UnicodeEncodeError (HTTP 500).
    segments = token.split(".") if isinstance(token, str) and token.isascii() else []

    if len(segments) != 3 or not all(segments):
        raise ServiceTokenError

    return segments[0], segments[1], segments[2]


def _b64url_decode(segment: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(segment.encode("ascii") + b"=" * (-len(segment) % 4))
    except (binascii.Error, ValueError):
        raise ServiceTokenError from None


def _decode_json(segment: str) -> dict[str, Any]:
    try:
        decoded = json.loads(_b64url_decode(segment))
    except (UnicodeDecodeError, ValueError):
        raise ServiceTokenError from None

    if not isinstance(decoded, dict):
        raise ServiceTokenError

    return decoded


def _audience_matches(audience: Any, expected: str) -> bool:
    """Aceita `aud` como texto ou lista, como preve o JWT (RFC 7519)."""

    if isinstance(audience, str):
        return audience == expected

    if isinstance(audience, list):
        return expected in audience

    return False


def _parse_jwks(jwks: Mapping[str, Any]) -> dict[str, rsa.RSAPublicKey]:
    """Chaves RSA de assinatura do JWK Set, por `kid`. Entradas invalidas sao ignoradas."""

    keys: dict[str, rsa.RSAPublicKey] = {}
    entries = jwks.get("keys") if isinstance(jwks, Mapping) else None

    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, Mapping) or entry.get("kty") != "RSA":
            continue

        kid, modulus, exponent = entry.get("kid"), entry.get("n"), entry.get("e")

        if not all(isinstance(value, str) and value for value in (kid, modulus, exponent)):
            continue

        try:
            public_key = rsa.RSAPublicNumbers(
                int.from_bytes(_b64url_decode(exponent), "big"),
                int.from_bytes(_b64url_decode(modulus), "big"),
            ).public_key()
        except (ServiceTokenError, ValueError):
            continue

        if public_key.key_size >= MIN_RSA_KEY_SIZE_BITS:
            keys[kid] = public_key

    return keys
