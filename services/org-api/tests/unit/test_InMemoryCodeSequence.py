"""Testes da sequencia de codigos em memoria (RN-ORG-110)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from org_api.infrastructure.repositories import InMemoryCodeSequence


def test_SequenciaComecaEmUmECresce() -> None:
    sequence = InMemoryCodeSequence()

    assert [sequence.next_value() for _ in range(3)] == [1, 2, 3]


def test_SequenciaPodeContinuarDeUmValorAnterior() -> None:
    assert InMemoryCodeSequence(last_value=9999).next_value() == 10000


def test_ChamadasSimultaneasNuncaRepetemONumero() -> None:
    sequence = InMemoryCodeSequence()

    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: sequence.next_value(), range(200)))

    assert len(set(values)) == 200
