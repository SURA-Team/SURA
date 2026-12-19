"""Nomes de cargo de varias pessoas em Estrutura Organizacional (ADR-015).

Usado na escolha do responsavel (SPEC-035, D5) e nas pessoas do detalhe (SPEC-036, D23).
"""

from __future__ import annotations

from collections.abc import Iterable

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.job_titles import JobTitles


def lookup_job_title_names(
    job_titles: JobTitles, job_title_ids: Iterable[str], correlation_id: str | None
) -> dict[str, str]:
    """`{ cargo: nome }`, numa chamada; vazio sem Estrutura Organizacional."""

    ids = list(dict.fromkeys(job_title_ids))
    if not ids:
        return {}
    try:
        refs = job_titles.lookup(ids, correlation_id)
    except DependencyUnavailableError:
        return {}
    return {ref.id: ref.name for ref in refs}
