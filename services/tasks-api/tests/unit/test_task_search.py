"""Regras puras da busca: o bloco do resultado e o dia local (SPEC-039, D3, D5 e D8)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

from stored_tasks import RETURNED_BY_BRUNO, build_task

from tasks_api.application.search_tasks import local_now, present_filters
from tasks_api.domain.task_search import (
    LocalNow,
    SearchBox,
    SearchDue,
    SearchFilters,
    SearchScope,
    SearchStatus,
    search_box,
)


def test_bloco_do_resultado_para_quem_busca() -> None:
    reminder = build_task(assignee_id="ana")
    sent = build_task()
    returned = build_task(**RETURNED_BY_BRUNO)

    assert search_box(reminder, "ana", SearchScope.MINE) is SearchBox.REMINDERS
    assert search_box(sent, "ana", SearchScope.MINE) is SearchBox.SENT
    assert search_box(sent, "bruno", SearchScope.MINE) is SearchBox.RECEIVED
    assert search_box(returned, "ana", SearchScope.MINE) is SearchBox.SENT
    assert search_box(sent, "gestor", SearchScope.TEAM) is SearchBox.TEAM


def test_dia_local_no_fuso_e_a_hora_no_minuto() -> None:
    # 02:30:59 UTC de 09/12 ainda e 08/12, 23:30, em Sao Paulo.
    now = datetime(2026, 12, 9, 2, 30, 59, tzinfo=UTC)

    assert local_now(now, "America/Sao_Paulo") == LocalNow(date(2026, 12, 8), time(23, 30))


def test_proximos_7_dias_vai_de_hoje_ao_setimo_dia_depois() -> None:
    assert LocalNow(date(2026, 12, 8), time(12, 0)).last_upcoming_day == date(2026, 12, 15)


def test_o_log_leva_so_o_nome_dos_filtros_presentes() -> None:
    filters = SearchFilters(
        terms=("lampada",),
        statuses=frozenset({SearchStatus.DONE}),
        due=SearchDue.TODAY,
    )

    assert present_filters(filters) == ("q", "status", "due")
    assert present_filters(SearchFilters(assignee_id="u-1", due_from=date(2026, 1, 1))) == (
        "assigneeId",
        "dueFrom",
    )
