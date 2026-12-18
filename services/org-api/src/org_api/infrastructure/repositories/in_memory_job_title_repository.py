"""Repositorio em memoria de cargos, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from threading import RLock

from org_api.application.errors import (
    InvalidJobTitleParentError,
    JobTitleAlreadyExistsError,
    JobTitleHierarchyCycleError,
    JobTitleNotFoundError,
)
from org_api.application.ports.job_title_repository import (
    JobTitlePage,
    JobTitleQuery,
    JobTitleRemoval,
    JobTitleSortBy,
)
from org_api.domain.job_title import JobTitle, JobTitleData


class InMemoryJobTitleRepository:
    """Guarda os cargos em dicionario, com a filtragem e a ordenacao da listagem."""

    def __init__(self, job_titles: list[JobTitle] | None = None) -> None:
        self._job_titles: dict[str, JobTitle] = {}
        self._lock = RLock()
        for job_title in job_titles or []:
            self.save(job_title)

    def save(self, job_title: JobTitle) -> None:
        with self._lock:
            owner = self.get_by_name_key(job_title.name_key)
            if owner is not None and owner.job_title_id != job_title.job_title_id:
                raise JobTitleAlreadyExistsError

            self._job_titles[job_title.job_title_id] = job_title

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

    def child_ids(self, job_title_id: str) -> frozenset[str]:
        return frozenset(
            job_title.job_title_id
            for job_title in self._job_titles.values()
            if job_title.parent_job_title_id == job_title_id
        )

    def update_parent(
        self,
        job_title_id: str,
        parent_job_title_id: str | None,
        updated_at: datetime,
    ) -> JobTitle:
        with self._lock:
            current = self._get(job_title_id)
            if parent_job_title_id is not None:
                parent = self._job_titles.get(parent_job_title_id)
                if parent is None or not parent.is_active:
                    raise InvalidJobTitleParentError
                if parent_job_title_id in self.descendant_ids(job_title_id):
                    raise JobTitleHierarchyCycleError

            updated = replace(
                current, parent_job_title_id=parent_job_title_id, updated_at=updated_at
            )
            self._job_titles[job_title_id] = updated
            return updated

    def update_data(
        self, job_title_id: str, data: JobTitleData, updated_at: datetime
    ) -> JobTitle:
        with self._lock:
            updated = self._get(job_title_id).with_data(data, updated_at=updated_at)
            self.save(updated)

            return updated

    def activate(self, job_title_id: str, updated_at: datetime) -> JobTitle:
        with self._lock:
            active = self._get(job_title_id).activate(updated_at=updated_at)
            self._job_titles[job_title_id] = active

            return active

    def inactivate(
        self,
        job_title_id: str,
        updated_at: datetime,
        before_commit: Callable[[], None],
    ) -> JobTitleRemoval:
        with self._lock:
            inactive = self._get(job_title_id).inactivate(updated_at=updated_at)
            before_commit()

            self._job_titles[job_title_id] = inactive
            return self._relink_children(inactive, updated_at)

    def delete(self, job_title_id: str, updated_at: datetime) -> JobTitleRemoval:
        with self._lock:
            removal = self._relink_children(self._get(job_title_id), updated_at)
            del self._job_titles[job_title_id]

            return removal

    def _get(self, job_title_id: str) -> JobTitle:
        job_title = self._job_titles.get(job_title_id)
        if job_title is None:
            raise JobTitleNotFoundError

        return job_title

    def _relink_children(self, removed: JobTitle, updated_at: datetime) -> JobTitleRemoval:
        """Passa os cargos diretamente abaixo ao superior do removido, ou ao topo (D7)."""

        children = tuple(sorted(self.child_ids(removed.job_title_id)))
        for child_id in children:
            self._job_titles[child_id] = replace(
                self._job_titles[child_id],
                parent_job_title_id=removed.parent_job_title_id,
                updated_at=updated_at,
            )

        return JobTitleRemoval(removed, children)


def _matches_search(job_title: JobTitle, search: str | None) -> bool:
    if not search:
        return True

    return search.casefold() in job_title.name.casefold()


def _sort_key(sort_by: JobTitleSortBy):
    if sort_by is JobTitleSortBy.CREATED_AT:
        return lambda job_title: (job_title.created_at, job_title.job_title_id)

    return lambda job_title: (job_title.name.casefold(), job_title.job_title_id)
