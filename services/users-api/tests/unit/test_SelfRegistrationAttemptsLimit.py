"""Limite de recusas por CPF em uso no caso de uso do autocadastro (ADR-057, T023).

O repositorio e um duble que lanca as recusas: a ordem das verificacoes contra o banco
fica nos testes de contrato e de integracao.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from users_api.application.errors import (
    CpfAlreadyInUseError,
    CpfAttemptsExceededError,
    CpfRefusalsUnavailableError,
)
from users_api.application.self_registration_service import SelfRegistrationService
from users_api.domain.audit import AuditAction, AuditCategory
from users_api.domain.permissions import Principal
from users_api.domain.registration import PersonalAddress, Registration
from users_api.infrastructure.audit_trail import InMemoryAuditTrail

USER_ID = "user-9"
CPF = "11144477735"
NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
REGISTRATION = Registration(
    first_name="Adriana",
    last_name="Almeida",
    cpf=CPF,
    phone="41999998888",
    address=PersonalAddress("80010000", "Rua XV de Novembro", "Centro", "Curitiba", "PR"),
    photo_file_id="file-1",
)


class RefusingRepository:
    """Recusa `complete` como o repositorio real, sem chegar a confirmacao."""

    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls: list[datetime] = []

    def start_registration(self, user_id: str) -> bool:
        return False

    def complete(self, user_id, registration, now, before_commit) -> None:
        self.calls.append(now)
        # Recusado antes da confirmacao: `before_commit` (o `linkFile`) nao roda.
        raise self.error


class PhotoLinks:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def link(self, file_id: str, user_id: str) -> None:
        self.calls.append(file_id)


class Unused:
    def __getattr__(self, name: str):  # pragma: no cover - nao deve ser usado
        raise AssertionError(f"nao deveria chamar {name}")


def _complete(error: Exception) -> tuple[InMemoryAuditTrail, PhotoLinks, RefusingRepository]:
    repository = RefusingRepository(error)
    audit, links = InMemoryAuditTrail(), PhotoLinks()
    service = SelfRegistrationService(
        repository, Unused(), Unused(), audit, Unused(), clock=lambda: NOW
    )

    with pytest.raises(type(error)):
        service.complete(
            Principal((), user_id=USER_ID), REGISTRATION, links, "token", "corr-1"
        )

    return audit, links, repository


def test_LimiteAtingidoAuditaSemCpfENaoVinculaAFoto() -> None:
    audit, links, repository = _complete(CpfAttemptsExceededError(3600))

    assert repository.calls == [NOW]
    assert links.calls == []
    [event] = audit.events
    assert event.action == AuditAction.USER_REGISTRATION_ATTEMPTS_EXCEEDED
    assert (event.user_id, event.resource_id, event.correlation_id) == (USER_ID, USER_ID, "corr-1")
    assert event.success is False
    assert event.category == AuditCategory.SECURITY
    assert event.metadata == {"retryAfterSeconds": 3600}
    assert CPF not in repr(event)


def test_CpfEmUsoAuditaAsRecusasNaJanelaSemCpf() -> None:
    audit, links, _ = _complete(CpfAlreadyInUseError(refusals_in_window=3))

    assert links.calls == []
    [event] = audit.events
    assert event.action == AuditAction.USER_REGISTRATION_CPF_REFUSED
    assert event.success is False
    assert event.metadata == {"refusalsInWindow": 3}
    assert CPF not in repr(event)


def test_FalhaAoContarARecusaNaoAuditaComoCpfEmUso() -> None:
    # *Fail closed*: sem a recusa contada, a resposta e 503, e nao 409.
    audit, links, _ = _complete(CpfRefusalsUnavailableError())

    assert links.calls == []
    assert audit.events == []
