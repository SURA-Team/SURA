"""Ports da consulta de endereco por CEP (ADR-027, TASK-USER-016)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from users_api.domain.address import Address


class AddressProviderUnavailableError(Exception):
    """O provedor nao respondeu no tempo limite, falhou ou esta com o circuito aberto."""


class AddressCacheUnavailableError(Exception):
    """O cache nao respondeu. Ele nao e fonte de verdade: a consulta segue sem ele."""


class LookupRateLimiterUnavailableError(Exception):
    """O limitador de consultas nao respondeu; a consulta e impedida (fail closed)."""


class AddressProvider(Protocol):
    def find(self, postal_code: str) -> Address | None:
        """Endereco do CEP (8 digitos), ou None quando o provedor nao o encontra.

        Lanca AddressProviderUnavailableError em timeout, falha ou circuito aberto.
        """
        ...


class CachedLookupKind(StrEnum):
    FOUND = "found"
    NOT_FOUND = "not_found"


@dataclass(frozen=True, slots=True)
class CachedLookup:
    """Resultado guardado no cache: o endereco encontrado ou o CEP nao encontrado."""

    kind: CachedLookupKind
    address: Address | None = None


class AddressCache(Protocol):
    def get(self, postal_code: str) -> CachedLookup | None:
        """Resultado guardado, ou None sem entrada. Falha: AddressCacheUnavailableError."""
        ...

    def put(self, postal_code: str, result: CachedLookup) -> None:
        """Guarda o resultado pela validade decidida. Falha: AddressCacheUnavailableError."""
        ...


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    allowed: bool
    retry_after_seconds: int = 0


class LookupRateLimiter(Protocol):
    def hit(self, subject: str) -> RateLimitDecision:
        """Conta uma consulta de `subject`. Falha: LookupRateLimiterUnavailableError."""
        ...
