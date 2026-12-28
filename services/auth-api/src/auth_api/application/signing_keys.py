"""Chaves de assinatura do access token e do token de servico em RS256.

So a Auth API detem a chave privada; os demais servicos verificam o token com a chave
publica, sem segredo compartilhado. A verificacao aceita um conjunto de chaves publicas,
identificadas pelo `kid` do cabecalho do JWT, para que a chave anterior continue valida
durante a janela de rotacao (ADR-005, secao "Assinatura e chaves").

O access token (TASK-AUTH-014) e o token de servico (ADR-031, SPEC-004) tem pares de
chaves separados, montados pela mesma carga, cada um com a propria configuracao
(pesquisa da SPEC-004, R2).

A chave privada nunca vem de variavel de ambiente em texto claro nem do repositorio
(TASK-AUTH-014): vem do AWS Secrets Manager ou, no ambiente local, de arquivo nao
versionado, conforme o ADR-022.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Any

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from auth_api.application.ports.secret_reader import SecretReader

if TYPE_CHECKING:
    from auth_api.settings import AuthSettings

logger = logging.getLogger(__name__)

ACCESS_TOKEN_ALGORITHM = "RS256"
# Tamanho minimo da chave RSA exigido pela TASK-AUTH-014.
MIN_RSA_KEY_SIZE_BITS = 2048
RSA_PUBLIC_EXPONENT = 65537
# Ambientes em que, sem chave configurada, o processo gera uma chave temporaria. Em
# `development` a chave vem de arquivo ou do Secrets Manager, e em producao sempre do
# Secrets Manager (settings.py). Decisao de Henrique Gravi de 2026-11-10 (TASK-AUTH-014).
EPHEMERAL_KEY_ENVS = frozenset({"local", "test"})

ACCESS_TOKEN_DESCRIPTION = "access token"
SERVICE_TOKEN_DESCRIPTION = "token de servico"


@dataclass(frozen=True, slots=True)
class _KeySetSource:
    """Configuracao de um conjunto de chaves: nomes das variaveis e valores lidos."""

    description: str
    secret_id_name: str
    secret_id: str
    file_name: str
    file_path: str
    additional_files_name: str
    additional_files: tuple[str, ...]
    reference: str


class SigningKeyError(ValueError):
    """Chave ausente, ilegivel ou fraca. A mensagem nunca traz o material da chave."""


class SigningKeySet:
    """Chave privada vigente e chaves publicas aceitas na verificacao, por `kid`."""

    def __init__(
        self,
        private_key: rsa.RSAPrivateKey,
        additional_public_keys: Iterable[rsa.RSAPublicKey] = (),
        *,
        token_description: str = ACCESS_TOKEN_DESCRIPTION,
    ) -> None:
        _require_minimum_size(private_key.key_size, "chave privada", token_description)
        current_public_key = private_key.public_key()

        self._private_key = private_key
        self._kid = compute_kid(current_public_key)
        self._public_keys: dict[str, rsa.RSAPublicKey] = {self._kid: current_public_key}

        for public_key in additional_public_keys:
            _require_minimum_size(public_key.key_size, "chave publica adicional", token_description)
            self._public_keys.setdefault(compute_kid(public_key), public_key)

    @property
    def kid(self) -> str:
        """`kid` da chave privada vigente, usado no cabecalho dos tokens emitidos."""

        return self._kid

    @property
    def public_kids(self) -> tuple[str, ...]:
        """`kid` de todas as chaves publicas aceitas na verificacao."""

        return tuple(self._public_keys)

    def sign(self, signing_input: bytes) -> bytes:
        """Assina com RSASSA-PKCS1-v1_5 e SHA-256, que e o RS256 do JWT."""

        return self._private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())

    def verify(self, kid: str, signing_input: bytes, signature: bytes) -> bool:
        """Confere a assinatura com a chave publica do `kid`; `kid` desconhecido e recusado."""

        public_key = self._public_keys.get(kid)

        if public_key is None:
            return False

        try:
            public_key.verify(signature, signing_input, padding.PKCS1v15(), hashes.SHA256())
        except InvalidSignature:
            return False

        return True

    def to_jwks(self) -> dict[str, list[dict[str, str]]]:
        """Chaves publicas no formato JWK Set (RFC 7517), sem nenhum dado da chave privada."""

        return {"keys": [public_key_to_jwk(key) for key in self._public_keys.values()]}

    def __repr__(self) -> str:
        # O repr nunca inclui a chave privada, para nao vazar em log ou traceback.
        return f"SigningKeySet(kid={self._kid!r}, public_kids={list(self._public_keys)!r})"


def compute_kid(public_key: rsa.RSAPublicKey) -> str:
    """`kid` derivado da propria chave: o thumbprint JWK SHA-256 da RFC 7638.

    Assim o `kid` nao depende de configuracao e muda sempre que o par de chaves muda.
    """

    jwk = _public_numbers_to_jwk_members(public_key)
    canonical = json.dumps(
        {"e": jwk["e"], "kty": "RSA", "n": jwk["n"]},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")

    return _b64url(hashlib.sha256(canonical).digest())


def public_key_to_jwk(public_key: rsa.RSAPublicKey) -> dict[str, str]:
    """Representa a chave publica como JWK de assinatura RS256."""

    members = _public_numbers_to_jwk_members(public_key)

    return {
        "kty": "RSA",
        "use": "sig",
        "alg": ACCESS_TOKEN_ALGORITHM,
        "kid": compute_kid(public_key),
        "n": members["n"],
        "e": members["e"],
    }


def load_private_key_pem(
    pem: bytes, *, token_description: str = ACCESS_TOKEN_DESCRIPTION
) -> rsa.RSAPrivateKey:
    """Le a chave privada RSA em PEM, sem senha, e exige no minimo 2048 bits."""

    try:
        private_key = serialization.load_pem_private_key(pem, password=None)
    except (ValueError, TypeError, UnsupportedAlgorithm):
        # `from None`: a excecao original nao e encadeada, para nada da chave chegar ao log.
        raise SigningKeyError(
            f"A chave privada do {token_description} nao e uma chave PEM valida."
        ) from None

    if not isinstance(private_key, rsa.RSAPrivateKey):
        raise SigningKeyError(
            f"A chave privada do {token_description} deve ser RSA (RS256, ADR-005)."
        )

    _require_minimum_size(private_key.key_size, "chave privada", token_description)

    return private_key


def load_public_key_pem(
    pem: bytes, *, token_description: str = ACCESS_TOKEN_DESCRIPTION
) -> rsa.RSAPublicKey:
    """Le uma chave publica RSA em PEM e exige no minimo 2048 bits."""

    try:
        public_key = serialization.load_pem_public_key(pem)
    except (ValueError, TypeError, UnsupportedAlgorithm):
        raise SigningKeyError(
            f"A chave publica adicional do {token_description} nao e uma chave PEM valida."
        ) from None

    if not isinstance(public_key, rsa.RSAPublicKey):
        raise SigningKeyError(
            f"A chave publica adicional do {token_description} deve ser RSA (RS256, ADR-005)."
        )

    _require_minimum_size(public_key.key_size, "chave publica adicional", token_description)

    return public_key


def load_signing_key_set(
    settings: AuthSettings,
    *,
    secret_reader: SecretReader | None = None,
) -> SigningKeySet:
    """Monta o conjunto de chaves do access token a partir da configuracao.

    Ordem: AWS Secrets Manager (`JWT_PRIVATE_KEY_SECRET_ID`), arquivo local nao versionado
    (`JWT_PRIVATE_KEY_FILE`, ADR-022) e, so em `local` e `test`, uma chave temporaria do
    processo. As chaves publicas da janela de rotacao vem de `JWT_ADDITIONAL_PUBLIC_KEY_FILES`
    e, no Secrets Manager, da versao anterior do segredo (`AWSPREVIOUS`).
    """

    source = _KeySetSource(
        description=ACCESS_TOKEN_DESCRIPTION,
        secret_id_name="JWT_PRIVATE_KEY_SECRET_ID",
        secret_id=settings.jwt_private_key_secret_id,
        file_name="JWT_PRIVATE_KEY_FILE",
        file_path=settings.jwt_private_key_file,
        additional_files_name="JWT_ADDITIONAL_PUBLIC_KEY_FILES",
        additional_files=settings.jwt_additional_public_key_files,
        reference="ADR-005, TASK-AUTH-014",
    )

    return _load_key_set(source, settings.sura_env, secret_reader)


def load_service_signing_key_set(
    settings: AuthSettings,
    *,
    access_token_keys: SigningKeySet,
    secret_reader: SecretReader | None = None,
) -> SigningKeySet:
    """Monta o conjunto de chaves do token de servico (ADR-031, SPEC-004).

    Mesmas regras do access token, com a configuracao propria:
    `SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID`, `SERVICE_TOKEN_PRIVATE_KEY_FILE` e
    `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES`. A chave temporaria de `local` e `test` e
    propria do token de servico. Recusa a configuracao em que o `kid` vigente coincide com
    um `kid` do access token, porque os dois pares tem de ser separados (FR-004; pesquisa,
    R2).
    """

    source = _KeySetSource(
        description=SERVICE_TOKEN_DESCRIPTION,
        secret_id_name="SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID",
        secret_id=settings.service_token_private_key_secret_id,
        file_name="SERVICE_TOKEN_PRIVATE_KEY_FILE",
        file_path=settings.service_token_private_key_file,
        additional_files_name="SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES",
        additional_files=settings.service_token_additional_public_key_files,
        reference="ADR-031, SPEC-004",
    )
    key_set = _load_key_set(source, settings.sura_env, secret_reader)

    if key_set.kid in access_token_keys.public_kids:
        raise SigningKeyError(
            "O kid vigente do token de servico coincide com um kid do access token: configure "
            "um par de chaves proprio em SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID ou "
            "SERVICE_TOKEN_PRIVATE_KEY_FILE (ADR-031, SPEC-004)."
        )

    return key_set


def _load_key_set(
    source: _KeySetSource,
    sura_env: str,
    secret_reader: SecretReader | None,
) -> SigningKeySet:
    description = source.description
    additional_public_keys = tuple(
        load_public_key_pem(
            _read_key_file(path, source.additional_files_name),
            token_description=description,
        )
        for path in source.additional_files
    )

    if source.secret_id:
        if secret_reader is None:
            raise SigningKeyError(
                f"{source.secret_id_name} exige o leitor do AWS Secrets Manager, "
                "montado em api/dependencies.py."
            )

        secret_value = secret_reader.read_secret_string(source.secret_id)
        private_key = load_private_key_pem(
            secret_value.encode("utf-8"), token_description=description
        )
        previous_value = secret_reader.read_previous_secret_string(source.secret_id)

        if previous_value is not None:
            previous_public_key = load_private_key_pem(
                previous_value.encode("utf-8"), token_description=description
            ).public_key()
            additional_public_keys = (*additional_public_keys, previous_public_key)

        return SigningKeySet(private_key, additional_public_keys, token_description=description)

    if source.file_path:
        private_key = load_private_key_pem(
            _read_key_file(source.file_path, source.file_name), token_description=description
        )
        return SigningKeySet(private_key, additional_public_keys, token_description=description)

    if sura_env in EPHEMERAL_KEY_ENVS:
        return SigningKeySet(
            _get_process_ephemeral_private_key(source),
            additional_public_keys,
            token_description=description,
        )

    if sura_env == "production":
        raise SigningKeyError(
            f"Configure {source.secret_id_name} (AWS Secrets Manager) para assinar o "
            f"{description} em SURA_ENV=production ({source.reference})."
        )

    raise SigningKeyError(
        f"Configure {source.file_name} ou {source.secret_id_name} para assinar o "
        f"{description} em SURA_ENV={sura_env}: a chave temporaria so vale em local e test "
        f"({source.reference})."
    )


def generate_private_key() -> rsa.RSAPrivateKey:
    """Gera um par RSA de 2048 bits para testes e para a chave temporaria do processo."""

    return rsa.generate_private_key(
        public_exponent=RSA_PUBLIC_EXPONENT,
        key_size=MIN_RSA_KEY_SIZE_BITS,
    )


# Uma chave temporaria por tipo de token, para que o access token e o token de servico
# nunca compartilhem o par, nem em `local` e `test`.
_ephemeral_private_keys: dict[str, rsa.RSAPrivateKey] = {}
_ephemeral_private_key_lock = Lock()


def _get_process_ephemeral_private_key(source: _KeySetSource) -> rsa.RSAPrivateKey:
    """Chave unica por processo e por tipo de token, para que o processo todo concorde.

    Os tokens emitidos com ela deixam de valer quando o processo reinicia.
    """

    with _ephemeral_private_key_lock:
        private_key = _ephemeral_private_keys.get(source.description)

        if private_key is None:
            logger.warning(
                f"Chave do {source.description} nao configurada: usando chave temporaria do "
                f"processo. Configure {source.file_name} para manter os tokens entre "
                "reinicios (ADR-022)."
            )
            private_key = generate_private_key()
            _ephemeral_private_keys[source.description] = private_key

        return private_key


def _read_key_file(path: str, setting_name: str) -> bytes:
    """Le o arquivo da chave; o erro cita so a configuracao, nunca o conteudo."""

    try:
        return Path(path).read_bytes()
    except OSError:
        raise SigningKeyError(f"Nao foi possivel ler o arquivo indicado em {setting_name}.") from None


def _require_minimum_size(key_size: int, description: str, token_description: str) -> None:
    if key_size < MIN_RSA_KEY_SIZE_BITS:
        raise SigningKeyError(
            f"A {description} do {token_description} deve ter ao menos "
            f"{MIN_RSA_KEY_SIZE_BITS} bits (TASK-AUTH-014)."
        )


def _public_numbers_to_jwk_members(public_key: rsa.RSAPublicKey) -> dict[str, Any]:
    numbers = public_key.public_numbers()

    return {"n": _b64url_uint(numbers.n), "e": _b64url_uint(numbers.e)}


def _b64url_uint(value: int) -> str:
    length = max(1, (value.bit_length() + 7) // 8)
    return _b64url(value.to_bytes(length, "big"))


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
