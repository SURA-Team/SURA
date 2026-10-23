"""Consulta de endereco por CEP, `lookupAddressByPostalCode` (ADR-027, TASK-USER-016).

Ordem: o limite de consultas por usuario, depois o cache e, sem entrada, o provedor.
Decisoes de Eduardo Kipper de 2026-10-22 (rascunho do contrato de Usuarios no PR irmao):

- 30 consultas por minuto por usuario; acima disso, HTTP 429. O limitador fora do ar
  impede a consulta (HTTP 503, fail closed), como nas convencoes dos contratos (ADR-009);
- cache de 7 dias no Redis para o CEP encontrado e para o nao encontrado. A falha do
  provedor (timeout, erro ou circuito aberto) nao e guardada: so um "nao encontrado"
  respondido pelo ViaCEP. O cache nao e fonte de verdade: fora do ar, a consulta segue
  direto no provedor.

Em todos os casos sem endereco, a resposta e `ADDRESS_NOT_FOUND`, e o cliente oferece o
preenchimento manual (ADR-027).
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

from sura_common.logging import build_log_record

from users_api.application.errors import (
    AddressLookupRateLimitedError,
    AddressNotFoundError,
)
from users_api.application.ports.address_lookup import (
    AddressCache,
    AddressCacheUnavailableError,
    AddressProvider,
    AddressProviderUnavailableError,
    CachedLookup,
    CachedLookupKind,
    LookupRateLimiter,
)
from users_api.domain.address import Address

LOGGER_NAME = "users_api.address_lookup"


def rate_limit_subject(user_id: str | None, access_token: str) -> str:
    """Quem conta para o limite: o `sub` do token; sem ele, a impressao digital do token.

    O token nunca e guardado inteiro: so o SHA-256 dele entra na chave do Redis.
    """

    if user_id:
        return f"user:{user_id}"

    return "token:" + hashlib.sha256(access_token.encode("utf-8")).hexdigest()


class AddressLookupService:
    def __init__(
        self,
        provider: AddressProvider,
        cache: AddressCache,
        rate_limiter: LookupRateLimiter,
        env: str = "local",
        logger: logging.Logger | None = None,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._rate_limiter = rate_limiter
        self._env = env
        self._logger = logger or logging.getLogger(LOGGER_NAME)

    def lookup(self, subject: str, postal_code: str, correlation_id: str | None) -> Address:
        """Endereco do CEP (8 digitos, ja validado).

        Lanca AddressLookupRateLimitedError acima do limite,
        LookupRateLimiterUnavailableError sem o limitador e AddressNotFoundError sem
        endereco.
        """

        decision = self._rate_limiter.hit(subject)
        if not decision.allowed:
            raise AddressLookupRateLimitedError(decision.retry_after_seconds)

        cached = self._read_cache(postal_code, correlation_id)
        if cached is not None:
            if cached.kind is CachedLookupKind.FOUND and cached.address is not None:
                return cached.address
            raise AddressNotFoundError

        try:
            address = self._provider.find(postal_code)
        except AddressProviderUnavailableError as exc:
            # O cliente preenche manualmente; a falha nao vai para o cache.
            raise AddressNotFoundError from exc

        if address is None:
            self._write_cache(postal_code, CachedLookup(CachedLookupKind.NOT_FOUND), correlation_id)
            raise AddressNotFoundError

        self._write_cache(
            postal_code, CachedLookup(CachedLookupKind.FOUND, address), correlation_id
        )

        return address

    def _read_cache(self, postal_code: str, correlation_id: str | None) -> CachedLookup | None:
        try:
            return self._cache.get(postal_code)
        except AddressCacheUnavailableError:
            self._log_cache_failure("read", correlation_id)
            return None

    def _write_cache(
        self, postal_code: str, result: CachedLookup, correlation_id: str | None
    ) -> None:
        try:
            self._cache.put(postal_code, result)
        except AddressCacheUnavailableError:
            self._log_cache_failure("write", correlation_id)

    def _log_cache_failure(self, operation: str, correlation_id: str | None) -> None:
        """Sem o CEP no log: junto do usuario, ele pode indicar onde a pessoa mora."""

        record: dict[str, Any] = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Cache da consulta de CEP indisponivel; a consulta segue sem ele",
            eventType="dependency_failure",
            dependency="redis",
            reason=f"cache_{operation}_failed",
            correlationId=correlation_id,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))
