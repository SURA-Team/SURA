"""Repositorio em memoria de cargos, para testes e ambiente local."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from org_api.application.errors import (
    JobTitleAlreadyExistsError,
    JobTitleHierarchyCycleError,
    JobTitleNotFoundError,
)
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.job_title_repository import (
    JobTitlePage,
    JobTitleQuery,
    JobTitleSortBy,
)
from org_api.domain.history import HistoryReference
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.infrastructure.repositories.in_memory_history_repository import (
    InMemoryHistoryRepository,
)


class InMemoryJobTitleRepository:
    """Guarda os cargos em dicionario, com a filtragem e a ordenacao da listagem.

    `history` guarda os itens do historico (SPEC-012).
    """

    def __init__(
        self,
        job_titles: list[JobTitle] | None = None,
        history: InMemoryHistoryRepository | None = None,
    ) -> None:
        self._job_titles: dict[str, JobTitle] = {}
        self.history = history or InMemoryHistoryRepository()
        for job_title in job_titles or []:
            self._write(job_title)

    def save(self, job_title: JobTitle, history: HistoryWriter) -> None:
        self.history.append(None, history(self._write(job_title), job_title))

    def _write(self, job_title: JobTitle) -> JobTitle | None:
        """Grava o cargo, sem historico, e devolve o anterior."""

        owner = self.get_by_name_key(job_title.name_key)
        if owner is not None and owner.job_title_id != job_title.job_title_id:
            raise JobTitleAlreadyExistsError

        previous = self._job_titles.get(job_title.job_title_id)
        self._job_titles[job_title.job_title_id] = job_title

        return previous

    def get_by_id(self, job_title_id: str) -> JobTitle | None:
        return self._job_titles.get(job_title_id)

    def get_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitle]:
        return {
            job_title_id: self._job_titles[job_title_id]
            for job_title_id in job_title_ids
            if job_title_id in self._job_titles
        }

    def get_by_name_key(self, name_key: str) -> JobTitle | None:
        for job_title in self._job_titles.values():
            if job_title.name_key == name_key:
                return job_title

        return None

    def list_page(self, query: JobTitleQuery) -> JobTitlePage:
        matching = [
            job_title
            for job_title in self._job_titles.values()
            if (not query.statuses or job_title.status in query.statuses)
            and _matches_search(job_title, query.search)
            and (query.job_title_ids is None or job_title.job_title_id in query.job_title_ids)
        ]
        matching.sort(key=_sort_key(query.sort_by), reverse=query.descending)

        return JobTitlePage(
            items=tuple(matching[query.offset : query.offset + query.limit]),
            total_items=len(matching),
        )

    def descendant_ids(self, job_title_id: str) -> frozenset[str]:
        found: set[str] = set()
        pending = [job_title_id]
        while pending:
            current = pending.pop()
            for job_title in self._job_titles.values():
                child_id = job_title.job_title_id
                if job_title.parent_job_title_id == current and child_id not in found:
                    found.add(child_id)
                    pending.append(child_id)

        # Um ciclo gravado fora do servico traria o proprio cargo de volta.
        found.discard(job_title_id)
        return frozenset(found)

    def update_parent(
        self,
        job_title_id: str,
        parent_job_title_id: str | None,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        current = self._job_titles.get(job_title_id)
        if current is None:
            raise JobTitleNotFoundError
        if parent_job_title_id is not None and parent_job_title_id in self.descendant_ids(
            job_title_id
        ):
            raise JobTitleHierarchyCycleError

        updated = replace(current, parent_job_title_id=parent_job_title_id, updated_at=updated_at)
        self._job_titles[job_title_id] = updated
        self.history.append(
            None,
            history(
                job_title_id,
                self._reference(current.parent_job_title_id),
                self._reference(parent_job_title_id),
            ),
        )
        return updated

    def update_data(
        self,
        job_title_id: str,
        data: JobTitleData,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        current = self._job_titles.get(job_title_id)
        if current is None:
            raise JobTitleNotFoundError

        updated = current.with_data(data, updated_at=updated_at)
        self.save(updated, history)

        return updated

    def _reference(self, job_title_id: str | None) -> HistoryReference | None:
        if job_title_id is None:
            return None

        job_title = self._job_titles.get(job_title_id)
        return HistoryReference(job_title_id, job_title.name if job_title is not None else None)

    def delete(self, job_title_id: str) -> None:
        self._job_titles.pop(job_title_id, None)


def _matches_search(job_title: JobTitle, search: str | None) -> bool:
    if not search:
        return True

    return search.casefold() in job_title.name.casefold()


def _sort_key(sort_by: JobTitleSortBy):
    if sort_by is JobTitleSortBy.CREATED_AT:
        return lambda job_title: (job_title.created_at, job_title.job_title_id)

    return lambda job_title: (job_title.name.casefold(), job_title.job_title_id)
