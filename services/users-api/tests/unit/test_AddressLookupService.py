"""Consulta de CEP: limite, cache e provedor (TASK-USER-016)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import pytest

from users_api.application.address_lookup_service import (
    AddressLookupService,
    rate_limit_subject,
)
from users_api.application.errors import (
    AddressLookupRateLimitedError,
    AddressNotFoundError,
)
from users_api.application.ports.address_lookup import (
    AddressCacheUnavailableError,
    AddressProviderUnavailableError,
    CachedLookup,
    CachedLookupKind,
    LookupRateLimiterUnavailableError,
    RateLimitDecision,
)
from users_api.domain.address import Address

ADDRESS = Address("80010000", "Rua XV de Novembro", "Centro", "Curitiba", "PR")


@dataclass
class FakeProvider:
    addresses: dict[str, Address] = field(default_factory=lambda: {"80010000": ADDRESS})
    available: bool = True
    calls: list[str] = field(default_factory=list)

    def find(self, postal_code: str) -> Address | None:
        self.calls.append(postal_code)
        if not self.available:
            raise AddressProviderUnavailableError
        return self.addresses.get(postal_code)


@dataclass
class FakeCache:
    entries: dict[str, CachedLookup] = field(default_factory=dict)
    available: bool = True

    def get(self, postal_code: str) -> CachedLookup | None:
        if not self.available:
            raise AddressCacheUnavailableError
        return self.entries.get(postal_code)

    def put(self, postal_code: str, result: CachedLookup) -> None:
        if not self.available:
            raise AddressCacheUnavailableError
        self.entries[postal_code] = result


@dataclass
class FakeLimiter:
    allowed: bool = True
    available: bool = True
    subjects: list[str] = field(default_factory=list)

    def hit(self, subject: str) -> RateLimitDecision:
        self.subjects.append(subject)
        if not self.available:
            raise LookupRateLimiterUnavailableError
        return RateLimitDecision(self.allowed, 0 if self.allowed else 42)


def _service(
    provider: FakeProvider | None = None,
    cache: FakeCache | None = None,
    limiter: FakeLimiter | None = None,
) -> tuple[AddressLookupService, FakeProvider, FakeCache, FakeLimiter]:
    provider = provider or FakeProvider()
    cache = cache or FakeCache()
    limiter = limiter or FakeLimiter()
    return AddressLookupService(provider, cache, limiter), provider, cache, limiter


def test_EncontradoVaiParaOCacheEASegundaConsultaNaoChamaOProvedor() -> None:
    service, provider, cache, _ = _service()

    assert service.lookup("user:u1", "80010000", None) == ADDRESS
    assert service.lookup("user:u1", "80010000", None) == ADDRESS

    assert provider.calls == ["80010000"]
    assert cache.entries["80010000"] == CachedLookup(CachedLookupKind.FOUND, ADDRESS)


def test_NaoEncontradoTambemVaiParaOCache() -> None:
    service, provider, cache, _ = _service()

    for _ in range(2):
        with pytest.raises(AddressNotFoundError):
            service.lookup("user:u1", "99999999", None)

    assert provider.calls == ["99999999"]
    assert cache.entries["99999999"] == CachedLookup(CachedLookupKind.NOT_FOUND)


def test_IndisponibilidadeEhNaoEncontradoSemIrParaOCache() -> None:
    service, provider, cache, _ = _service(provider=FakeProvider(available=False))

    with pytest.raises(AddressNotFoundError):
        service.lookup("user:u1", "80010000", None)

    assert cache.entries == {}
    provider.available = True
    assert service.lookup("user:u1", "80010000", None) == ADDRESS


def test_CacheForaDoArNaoImpedeAConsulta() -> None:
    service, provider, _, _ = _service(cache=FakeCache(available=False))

    assert service.lookup("user:u1", "80010000", None) == ADDRESS
    assert provider.calls == ["80010000"]


def test_AcimaDoLimiteNaoConsultaNemOCacheNemOProvedor() -> None:
    cache = FakeCache(entries={"80010000": CachedLookup(CachedLookupKind.FOUND, ADDRESS)})
    service, provider, _, _ = _service(cache=cache, limiter=FakeLimiter(allowed=False))

    with pytest.raises(AddressLookupRateLimitedError) as exc_info:
        service.lookup("user:u1", "80010000", None)

    assert exc_info.value.retry_after_seconds == 42
    assert provider.calls == []


def test_LimitadorForaDoArImpedeAConsulta() -> None:
    service, provider, _, _ = _service(limiter=FakeLimiter(available=False))

    with pytest.raises(LookupRateLimiterUnavailableError):
        service.lookup("user:u1", "80010000", None)

    assert provider.calls == []


def test_ConsultaDoCacheTambemContaNoLimite() -> None:
    service, _, _, limiter = _service()

    service.lookup("user:u1", "80010000", None)
    service.lookup("user:u1", "80010000", None)

    assert limiter.subjects == ["user:u1", "user:u1"]


def test_QuemContaNoLimiteEhOUsuarioOuAImpressaoDoToken() -> None:
    assert rate_limit_subject("u1", "token") == "user:u1"

    subject = rate_limit_subject(None, "token-secreto")
    assert subject == "token:" + hashlib.sha256(b"token-secreto").hexdigest()
    assert "token-secreto" not in subject
