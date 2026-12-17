"""Passo da situacao das propriedades na reconciliacao, com repositorios falsos
(SPEC-026, T042; pesquisa R4). O teste com o banco e o `test_property_inactivated_notice`.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.ports.directory import DirectoryPage, StructureRef
from chat_api.application.ports.repositories import PropertyChannel
from chat_api.domain.history import HistoryAction, HistoryEntry

T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


@dataclass
class _Store:
    marked: dict[str, datetime | None] = field(default_factory=dict)
    properties: dict[str, str] = field(default_factory=dict)
    history: list[tuple[str, HistoryEntry]] = field(default_factory=list)
    fail_on: set[str] = field(default_factory=set)


class _Conversations:
    def __init__(self, store: _Store) -> None:
        self._store = store

    def list_property_channels(self) -> list[PropertyChannel]:
        return [
            PropertyChannel(cid, self._store.properties[cid], at is not None)
            for cid, at in self._store.marked.items()
        ]

    def mark_property_inactivated(self, conversation_id: str, at: datetime) -> bool:
        if conversation_id in self._store.fail_on:
            raise RuntimeError("falha de teste")
        if self._store.marked[conversation_id] is not None:
            return False
        self._store.marked[conversation_id] = at
        return True

    def clear_property_inactivated(self, conversation_id: str) -> bool:
        if self._store.marked[conversation_id] is None:
            return False
        self._store.marked[conversation_id] = None
        return True


class _History:
    def __init__(self, store: _Store) -> None:
        self._store = store

    def append(self, conversation_id: str, entry: HistoryEntry) -> str:
        self._store.history.append((conversation_id, entry))
        return "h"


class _Realtime:
    def delete_expired_tickets(self) -> int:
        return 0


class _Members:
    def list_active_user_ids(self) -> list[str]:
        return []


@dataclass
class _Repos:
    conversations: Any
    history: Any
    realtime: Any
    members: Any
    link_previews: Any


class _LinkPreviews:
    """Limpeza das previas da SPEC-032, que roda antes do passo das propriedades."""

    def delete_expired_unattached(self, now: Any) -> int:
        return 0

    def delete_image_fetches_before(self, before: Any) -> None:
        return None


def _unit_of_work(store: _Store) -> Any:
    @contextmanager
    def unit() -> Iterator[_Repos]:
        yield _Repos(_Conversations(store), _History(store), _Realtime(), _Members(), _LinkPreviews())

    return unit


class _Users:
    def list_active(self, **_: Any) -> DirectoryPage:
        return DirectoryPage(items=(), page=1, page_size=100, total_items=0, total_pages=0)

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[Any]:
        return []


@dataclass
class _Structure:
    statuses: dict[str, str]
    down: bool = False
    calls: list[list[str]] = field(default_factory=list)

    def lookup_properties(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]:
        self.calls.append(list(ids))
        if self.down:
            raise DependencyUnavailableError("org-api")
        return [StructureRef(i, f"Hotel {i}", self.statuses[i]) for i in ids if i in self.statuses]

    def lookup_job_titles(self, ids: Sequence[str], correlation_id: str | None) -> list[Any]:
        return []


def _reconciliation(store: _Store, structure: _Structure | None) -> MemberReconciliation:
    return MemberReconciliation(
        _Users(),  # type: ignore[arg-type]
        _unit_of_work(store),
        member_sync=None,  # type: ignore[arg-type]
        clock=lambda: T0,
        structure=structure,  # type: ignore[arg-type]
    )


def _store(*channels: str) -> _Store:
    store = _Store()
    for index, cid in enumerate(channels):
        store.marked[cid] = None
        store.properties[cid] = f"p-{index}"
    return store


def test_grava_uma_vez_e_limpa_sem_item_na_reativacao() -> None:
    store = _store("c-0", "c-1")
    structure = _Structure({"p-0": "inactive", "p-1": "active"})
    reconciliation = _reconciliation(store, structure)

    report = reconciliation.run_pass("corr")
    assert store.marked == {"c-0": T0, "c-1": None}
    assert [(cid, e.action, e.occurred_at) for cid, e in store.history] == [
        ("c-0", HistoryAction.PROPERTY_INACTIVATED, T0)
    ]
    assert report.property_channels_checked == 2 and report.properties_inactivated == 1

    report = reconciliation.run_pass("corr")
    assert len(store.history) == 1 and report.properties_inactivated == 0

    structure.statuses["p-0"] = "active"
    report = reconciliation.run_pass("corr")
    assert store.marked["c-0"] is None and len(store.history) == 1
    assert report.properties_reactivated == 1


def test_sem_estrutura_nao_grava_nada() -> None:
    store = _store("c-0")
    report = _reconciliation(store, _Structure({"p-0": "inactive"}, down=True)).run_pass(None)
    assert store.marked == {"c-0": None} and not store.history
    assert report.property_lookup_unavailable == "org-api"


def test_propriedade_que_estrutura_nao_devolve_fica_como_esta() -> None:
    store = _store("c-0")
    report = _reconciliation(store, _Structure({})).run_pass(None)
    assert store.marked == {"c-0": None}
    assert report.property_channels_checked == 0


def test_falha_num_canal_nao_interrompe_o_passo() -> None:
    store = _store("c-0", "c-1")
    store.fail_on.add("c-0")
    report = _reconciliation(store, _Structure({"p-0": "inactive", "p-1": "inactive"})).run_pass(
        None
    )
    assert store.marked == {"c-0": None, "c-1": T0}
    assert report.property_failures == 1 and report.properties_inactivated == 1


def test_consulta_em_lotes_de_ate_100() -> None:
    store = _store(*(f"c-{i}" for i in range(205)))
    structure = _Structure({})
    _reconciliation(store, structure).run_pass(None)
    assert [len(call) for call in structure.calls] == [100, 100, 5]


def test_sem_estrutura_configurada_o_passo_nao_roda() -> None:
    store = _store("c-0")
    report = _reconciliation(store, None).run_pass(None)
    assert report.property_channels_checked == 0 and store.marked == {"c-0": None}
