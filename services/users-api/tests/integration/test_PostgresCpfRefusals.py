"""Limite de recusas por CPF em uso contra um PostgreSQL de verdade (ADR-057, T025).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel; o
banco e criado pelas migrations do Alembic, como em `test_PostgresSelfProfile.py`.
"""

from __future__ import annotations

import threading
import time
from datetime import timedelta

import pytest
import test_PostgresSelfProfile as self_profile
from sqlalchemy.orm import Session, sessionmaker
from test_PostgresSelfProfile import NOW, POSTGRES_URL, REGISTRATION

from users_api.application.errors import CpfAlreadyInUseError, CpfAttemptsExceededError
from users_api.domain.registration import Registration
from users_api.infrastructure.database import UserModel
from users_api.infrastructure.postgres_self_profile_repository import (
    PostgresSelfProfileRepository,
)

# O mesmo banco do teste de integracao do autocadastro, criado pelas migrations.
factory = self_profile.factory

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

FREE = Registration(
    first_name=REGISTRATION.first_name,
    last_name=REGISTRATION.last_name,
    cpf="52998224725",
    phone=REGISTRATION.phone,
    address=REGISTRATION.address,
)


def _refusals(factory: sessionmaker[Session], user_id: str) -> tuple[int, object]:
    with factory() as session:
        user = session.get(UserModel, user_id)
        return user.cpf_refusals_count, user.cpf_refusals_window_started_at


def _taken(factory: sessionmaker[Session]) -> PostgresSelfProfileRepository:
    """`outro` conclui com o CPF de REGISTRATION; `convidado` fica em cadastro pendente."""

    repository = PostgresSelfProfileRepository(factory)
    repository.complete("outro", REGISTRATION, NOW, lambda: None)
    repository.start_registration("convidado")
    return repository


def test_RecusaEGravadaMesmoComOAutocadastroRecusado(factory: sessionmaker[Session]) -> None:
    repository = _taken(factory)

    with pytest.raises(CpfAlreadyInUseError) as refused:
        repository.complete("convidado", REGISTRATION, NOW, lambda: None)

    assert refused.value.refusals_in_window == 1
    assert _refusals(factory, "convidado") == (1, NOW)
    with factory() as session:
        user = session.get(UserModel, "convidado")
        assert (user.status, user.cpf) == ("registration_pending", None)


def test_SextaChamadaEBloqueadaSemConsultarOCpf(factory: sessionmaker[Session]) -> None:
    repository = _taken(factory)
    for _ in range(5):
        with pytest.raises(CpfAlreadyInUseError):
            repository.complete("convidado", REGISTRATION, NOW, lambda: None)

    with pytest.raises(CpfAttemptsExceededError) as blocked:
        repository.complete("convidado", FREE, NOW + timedelta(hours=1), lambda: None)

    assert blocked.value.retry_after_seconds == 23 * 3600
    # O bloqueio nao conta como recusa por CPF em uso.
    assert _refusals(factory, "convidado") == (5, NOW)


def test_JanelaVencidaComecaOutra(factory: sessionmaker[Session]) -> None:
    repository = _taken(factory)
    for _ in range(5):
        with pytest.raises(CpfAlreadyInUseError):
            repository.complete("convidado", REGISTRATION, NOW, lambda: None)

    later = NOW + timedelta(hours=24)
    with pytest.raises(CpfAlreadyInUseError) as refused:
        repository.complete("convidado", REGISTRATION, later, lambda: None)

    assert refused.value.refusals_in_window == 1
    assert _refusals(factory, "convidado") == (1, later)


def test_CorridaDeIntegrityErrorTambemConta(factory: sessionmaker[Session]) -> None:
    """Os dois conferem o CPF antes da confirmacao do outro; o segundo cai na unicidade."""

    repository = PostgresSelfProfileRepository(factory)
    repository.start_registration("convidado")
    first_flushed = threading.Event()
    errors: list[Exception] = []

    def hold_before_commit() -> None:
        first_flushed.set()
        # Segura a confirmacao ate o segundo ter conferido o CPF e esperar na unicidade.
        time.sleep(1)

    def first() -> None:
        repository.complete("outro", REGISTRATION, NOW, hold_before_commit)

    def second() -> None:
        first_flushed.wait(5)
        try:
            repository.complete("convidado", REGISTRATION, NOW, lambda: None)
        except Exception as exc:  # noqa: BLE001 - o teste confere o tipo abaixo
            errors.append(exc)

    threads = [threading.Thread(target=first), threading.Thread(target=second)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)

    [error] = errors
    assert isinstance(error, CpfAlreadyInUseError)
    assert error.refusals_in_window == 1
    assert _refusals(factory, "convidado") == (1, NOW)


def test_RecusasSimultaneasDoMesmoUsuarioContamTodas(factory: sessionmaker[Session]) -> None:
    # A janela e lida com `FOR UPDATE`: nenhuma recusa se perde.
    repository = _taken(factory)
    errors: list[Exception] = []

    def refuse() -> None:
        try:
            repository.complete("convidado", REGISTRATION, NOW, lambda: None)
        except Exception as exc:  # noqa: BLE001 - o teste confere o tipo abaixo
            errors.append(exc)

    threads = [threading.Thread(target=refuse) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)

    assert len(errors) == 4
    assert all(isinstance(error, CpfAlreadyInUseError) for error in errors)
    assert sorted(error.refusals_in_window for error in errors) == [1, 2, 3, 4]
    assert _refusals(factory, "convidado") == (4, NOW)


def test_ChamadasSimultaneasNaoPassamDoLimite(factory: sessionmaker[Session]) -> None:
    # Oito chamadas simultaneas a partir de zero recusas: a recusa e contada na mesma
    # transacao do `FOR UPDATE`, entao so cinco chegam a consultar o CPF (ADR-057).
    repository = _taken(factory)
    errors: list[Exception] = []
    lock = threading.Lock()

    def refuse() -> None:
        try:
            repository.complete("convidado", REGISTRATION, NOW, lambda: None)
        except Exception as exc:  # noqa: BLE001 - o teste confere o tipo abaixo
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=refuse) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    refused = [error for error in errors if isinstance(error, CpfAlreadyInUseError)]
    blocked = [error for error in errors if isinstance(error, CpfAttemptsExceededError)]
    assert len(errors) == 8
    assert sorted(error.refusals_in_window for error in refused) == [1, 2, 3, 4, 5]
    assert len(blocked) == 3
    assert _refusals(factory, "convidado") == (5, NOW)
