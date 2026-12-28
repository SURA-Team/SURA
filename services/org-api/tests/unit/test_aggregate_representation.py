"""Regra unica de `null` e de omissao e o cliente das contagens (SPEC-011, T008, D3 e D8)."""

from __future__ import annotations

import pytest
from users_api_aggregates_stub import UsersAggregatesStub

from org_api.application.aggregates import OMITTED, put_aggregate, read_aggregate


def _count(stub: UsersAggregatesStub, ids: list[str]):
    return read_aggregate(lambda: stub.aggregates().count_by_job_titles(ids))


def test_ValorCalculadoInclusiveZero() -> None:
    counts = _count(UsersAggregatesStub(counts={"a": (2, 1)}), ["a", "b"])

    assert [(key, value.linked_users_count) for key, value in counts.items()] == [
        ("a", 2),
        ("b", 0),
    ]


@pytest.mark.parametrize("mode", ["down", "old", "timeout"])
def test_UsuariosForaLentoOuAntigoEIndisponivel(mode: str) -> None:
    assert _count(UsersAggregatesStub(mode=mode), ["a"]) is None


def test_ForaDoAlcanceEOmitido() -> None:
    assert _count(UsersAggregatesStub(mode="scoped"), ["a"]) is OMITTED


def test_CampoOmitidoNaoVaiNaRespostaENuloVai() -> None:
    body: dict[str, object] = {}

    put_aggregate(body, "omitido", OMITTED)
    put_aggregate(body, "indisponivel", None)
    put_aggregate(body, "zero", 0)

    assert body == {"indisponivel": None, "zero": 0}


def test_MaisDeCemCargosVaoEmLotes() -> None:
    stub = UsersAggregatesStub()

    _count(stub, [f"job-{index}" for index in range(205)])

    assert [len(r.url.params.get_list("jobTitleId")) for r in stub.requests] == [100, 100, 5]
