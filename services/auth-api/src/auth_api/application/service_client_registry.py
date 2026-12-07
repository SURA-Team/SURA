"""Cadastro dos servicos que pedem o token de servico (ADR-031, SPEC-004).

Os identificadores cadastrados vem de `REGISTERED_SERVICES`, no codigo; os hashes dos
segredos vem de um objeto JSON `{"<serviceId>": ["<hash>", "<hash>"]}`, lido do AWS
Secrets Manager (`SERVICE_CLIENT_SECRET_HASHES_SECRET_ID`) ou de arquivo nao versionado
(`SERVICE_CLIENT_SECRET_HASHES_FILE`), conforme a pesquisa da SPEC-004, R3.

O hash e SHA-256 do segredo: o segredo e aleatorio, com 256 bits, e nao uma senha escolhida
por pessoa, entao um hash lento nao traz ganho (decisao registrada no ADR-031).
"""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping, Sequence
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

from auth_api.application.ports.secret_reader import SecretReader
from auth_api.domain.service_client import (
    MAX_SECRET_HASHES_PER_SERVICE,
    REGISTERED_SERVICES,
    is_registered_service,
    is_valid_secret_hash,
)

if TYPE_CHECKING:
    from auth_api.settings import AuthSettings

# Hash conferido quando o servico nao e cadastrado ou nao tem hash, para que o tempo de
# resposta nao revele se o servico existe (pesquisa, R3). Nenhum segredo real tem este hash
# como valido, porque ele nunca entra no cadastro.
UNKNOWN_SERVICE_SECRET_HASH = hashlib.sha256(b"sura-servico-nao-cadastrado").hexdigest()


class ServiceClientRegistryError(ValueError):
    """Cadastro invalido. A mensagem nunca traz hash nem segredo."""


class ServiceAuthenticationResult(str, Enum):
    """Resultado da conferencia; o motivo da recusa vai so para a auditoria (FR-010)."""

    ACCEPTED = "accepted"
    UNKNOWN_SERVICE = "unknownService"
    INVALID_SECRET = "invalidSecret"


class ServiceClientRegistry:
    """Hashes dos segredos por servico cadastrado, validados na carga."""

    def __init__(self, secret_hashes: Mapping[str, Sequence[str]]) -> None:
        if not isinstance(secret_hashes, Mapping):
            raise ServiceClientRegistryError(
                "O cadastro dos servicos deve ser um objeto JSON com os hashes por servico."
            )

        validated: dict[str, tuple[str, ...]] = {}

        for service_id, hashes in secret_hashes.items():
            if not is_registered_service(service_id):
                raise ServiceClientRegistryError(
                    "O cadastro dos servicos tem um identificador fora de REGISTERED_SERVICES."
                )

            if isinstance(hashes, str) or not isinstance(hashes, Sequence):
                raise ServiceClientRegistryError(
                    f"Os hashes do servico {service_id} devem ser uma lista."
                )

            if len(hashes) > MAX_SECRET_HASHES_PER_SERVICE:
                raise ServiceClientRegistryError(
                    f"O servico {service_id} tem mais de {MAX_SECRET_HASHES_PER_SERVICE} hashes."
                )

            if not all(is_valid_secret_hash(value) for value in hashes):
                raise ServiceClientRegistryError(
                    f"O servico {service_id} tem um hash fora do formato SHA-256 hexadecimal."
                )

            if len(set(hashes)) != len(hashes):
                raise ServiceClientRegistryError(f"O servico {service_id} tem hash repetido.")

            validated[service_id] = tuple(hashes)

        self._secret_hashes = validated

    def authenticate(self, service_id: str, secret: str) -> ServiceAuthenticationResult:
        """Confere o segredo contra todos os hashes do servico, em tempo constante."""

        candidate = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        hashes = self._secret_hashes.get(service_id, ())

        if not hashes:
            # Sempre uma comparacao, para o servico sem hash ou nao cadastrado.
            hmac.compare_digest(candidate, UNKNOWN_SERVICE_SECRET_HASH)

            if not is_registered_service(service_id):
                return ServiceAuthenticationResult.UNKNOWN_SERVICE

            return ServiceAuthenticationResult.INVALID_SECRET

        # Sem parar no primeiro acerto: todas as comparacoes acontecem.
        matches = [hmac.compare_digest(candidate, stored) for stored in hashes]

        if any(matches):
            return ServiceAuthenticationResult.ACCEPTED

        return ServiceAuthenticationResult.INVALID_SECRET

    def __repr__(self) -> str:
        # Nunca inclui os hashes.
        return f"ServiceClientRegistry(services_with_secret={sorted(self._secret_hashes)!r})"


def load_service_client_registry(
    settings: AuthSettings,
    *,
    secret_reader: SecretReader | None = None,
) -> ServiceClientRegistry:
    """Monta o cadastro a partir da configuracao.

    Ordem: AWS Secrets Manager e arquivo local. Sem nenhum dos dois, todos os servicos de
    `REGISTERED_SERVICES` ficam sem hash e nenhum obtem token. A regra de origem por
    ambiente (so o Secrets Manager em `production`) e conferida em settings.py.
    """

    if settings.service_client_secret_hashes_secret_id:
        if secret_reader is None:
            raise ServiceClientRegistryError(
                "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID exige o leitor do AWS Secrets "
                "Manager, montado em api/dependencies.py."
            )

        raw = secret_reader.read_secret_string(settings.service_client_secret_hashes_secret_id)
        return ServiceClientRegistry(_parse(raw, "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID"))

    if settings.service_client_secret_hashes_file:
        try:
            raw = Path(settings.service_client_secret_hashes_file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            raise ServiceClientRegistryError(
                "Nao foi possivel ler o arquivo indicado em SERVICE_CLIENT_SECRET_HASHES_FILE."
            ) from None

        return ServiceClientRegistry(_parse(raw, "SERVICE_CLIENT_SECRET_HASHES_FILE"))

    return ServiceClientRegistry({})


def _parse(raw: str, setting_name: str) -> Mapping[str, Sequence[str]]:
    try:
        value = json.loads(raw)
    except ValueError:
        # `from None`: o conteudo do segredo nao vai para o traceback.
        raise ServiceClientRegistryError(
            f"O conteudo indicado em {setting_name} nao e um JSON valido."
        ) from None

    if not isinstance(value, dict):
        raise ServiceClientRegistryError(
            f"O conteudo indicado em {setting_name} deve ser um objeto JSON com os hashes "
            "por servico."
        )

    return value


__all__ = [
    "REGISTERED_SERVICES",
    "UNKNOWN_SERVICE_SECRET_HASH",
    "ServiceAuthenticationResult",
    "ServiceClientRegistry",
    "ServiceClientRegistryError",
    "load_service_client_registry",
]
