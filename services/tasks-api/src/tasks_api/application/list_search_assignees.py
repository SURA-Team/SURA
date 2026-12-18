"""Caso de uso `listSearchAssignees`: as pessoas do filtro de responsavel da busca
(SPEC-039, T027; D7).

Os responsaveis distintos do que quem pede ve, ate 500, vem do banco do `tasks-api`; o nome
vem de `lookupUserDirectory`, que devolve tambem quem ja foi inativado. O trecho do nome, a
ordem pelo nome e a pagina sao feitos em memoria, porque o nome e de outro servico (ADR-001)
e a lista e pequena. A foto e o cargo saem so para os itens da pagina, como no TAR 39.08;
sem Arquivos ou sem Estrutura Organizacional, o item sai sem eles (ADR-015). Sem Usuarios
nao ha nome para mostrar: `DependencyUnavailableError` (503).

Quem ainda nao tem nome (autocadastro nao concluido) fica de fora, porque
`AssigneeOption.name` e obrigatorio no contrato. `scope = team` espera a SPEC-038 (T020).
"""

from __future__ import annotations

import time as clock

from tasks_api.application.errors import TeamNotManagerError
from tasks_api.application.job_title_names import lookup_job_title_names
from tasks_api.application.list_assignee_options import (
    AssigneeOptionPageView,
    AssigneeOptionView,
)
from tasks_api.application.photo_url_batch import issue_photo_urls
from tasks_api.application.ports.job_titles import JobTitles
from tasks_api.application.ports.photo_urls import PhotoUrls
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.ports.search_log import SearchLog, SearchLogEntry
from tasks_api.application.ports.user_directory import UserDirectory
from tasks_api.domain.permissions import Principal
from tasks_api.domain.search_text import fold, name_matches
from tasks_api.domain.task_search import SearchScope


class ListSearchAssignees:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        photos: PhotoUrls,
        job_titles: JobTitles,
        search_log: SearchLog,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._users = users
        self._photos = photos
        self._job_titles = job_titles
        self._log = search_log

    def __call__(
        self,
        principal: Principal,
        *,
        scope: SearchScope,
        search: str | None,
        page: int,
        page_size: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> AssigneeOptionPageView:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"
        if scope is SearchScope.TEAM:
            # T020: a equipe vem da SPEC-038. Ate la, ninguem e gestor aqui.
            raise TeamNotManagerError

        started = clock.perf_counter()
        with self._unit_of_work() as repos:
            ids = repos.tasks.visible_assignee_ids(actor_id)
        entries = self._users.lookup(ids, correlation_id) if ids else []
        people = sorted(
            (
                entry
                for entry in entries
                if entry.name and (search is None or name_matches(entry.name, search))
            ),
            key=lambda entry: (fold(entry.name or ""), entry.id),
        )

        total_items = len(people)
        total_pages = -(-total_items // page_size)
        if total_pages:
            page = min(page, total_pages)
        shown = people[(page - 1) * page_size : page * page_size]
        photos = issue_photo_urls(
            self._photos,
            [entry.photo_file_id for entry in shown if entry.photo_file_id],
            access_token,
            correlation_id,
        )
        job_titles = lookup_job_title_names(
            self._job_titles,
            [entry.job_title_id for entry in shown if entry.job_title_id],
            correlation_id,
        )
        self._log.record(
            SearchLogEntry(
                operation="listSearchAssignees",
                scope=scope.value,
                filters=("search",) if search is not None else (),
                results=total_items,
                latency_ms=round((clock.perf_counter() - started) * 1000),
                correlation_id=correlation_id,
            )
        )
        return AssigneeOptionPageView(
            items=tuple(
                AssigneeOptionView(
                    id=entry.id,
                    name=entry.name or "",
                    job_title_name=job_titles.get(entry.job_title_id or ""),
                    photo_url=photos.get(entry.photo_file_id or ""),
                )
                for entry in shown
            ),
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
        )
