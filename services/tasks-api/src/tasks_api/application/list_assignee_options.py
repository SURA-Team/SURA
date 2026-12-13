"""Caso de uso `listAssigneeOptions`: colegas para a escolha do responsavel (SPEC-035, T057).

D5: a propriedade de quem pede vem de `lookupUserDirectory` com o `sub`; so o ativo com
propriedade ve colegas. Os colegas vem de `listUserDirectory` filtrado pela propriedade,
com a `search` e a paginacao. Quem pede fica fora: o aplicativo mostra "Eu (lembrete)" a
parte. O nome do cargo vem de Estrutura Organizacional e a foto de Arquivos; sem eles, o
item sai sem `jobTitleName` ou sem `photoUrl`, e a lista continua (ADR-015). Sem
Usuarios, `DependencyUnavailableError` (HTTP 503).

A paginacao e a do Servico de Usuarios: quando quem pede estaria na pagina, ele sai dela
e de `totalItems`; numa pagina em que ele nao aparece, o total ainda o conta (diferenca de
no maximo um item, sem segunda consulta). `totalPages` e sempre o do Servico de Usuarios,
porque as paginas sao as dele: recalcular pelo total sem quem pede escondia a ultima
pagina quando ela tinha um colega so (revisao do PR #177, bloqueio 1).

O colaborador ativo ainda sem nome (autocadastro nao concluido) fica fora da pagina,
porque `AssigneeOption.name` e obrigatorio no contrato.
"""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.job_titles import JobTitles
from tasks_api.application.ports.photo_urls import PhotoUrls
from tasks_api.application.ports.user_directory import DirectoryEntry, UserDirectory
from tasks_api.domain.permissions import Principal

# `issueFileReadUrl` recebe um arquivo por chamada: as fotos da pagina saem em paralelo.
PHOTO_URL_WORKERS = 8


@dataclass(frozen=True, slots=True)
class AssigneeOptionView:
    id: str
    name: str
    job_title_name: str | None = None
    photo_url: str | None = None


@dataclass(frozen=True, slots=True)
class AssigneeOptionPageView:
    items: tuple[AssigneeOptionView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class ListAssigneeOptions:
    def __init__(self, users: UserDirectory, job_titles: JobTitles, photos: PhotoUrls) -> None:
        self._users = users
        self._job_titles = job_titles
        self._photos = photos

    def __call__(
        self,
        principal: Principal,
        *,
        search: str | None,
        page: int,
        page_size: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> AssigneeOptionPageView:
        requester_id = principal.user_id
        assert requester_id is not None, "get_principal recusa o token sem usuario"

        requester = next(
            (e for e in self._users.lookup([requester_id], correlation_id) if e.id == requester_id),
            None,
        )
        if requester is None or not requester.active or requester.property_id is None:
            # Sem vinculo oficial vigente, so o lembrete e possivel (cenario 2.1).
            return AssigneeOptionPageView((), page, page_size, 0, 0)

        result = self._users.list_by_property(
            requester.property_id,
            search=search,
            page=page,
            page_size=page_size,
            correlation_id=correlation_id,
        )
        removed_self = any(entry.id == requester_id for entry in result.items)
        colleagues = [
            entry
            for entry in result.items
            if entry.id != requester_id and entry.active and entry.name is not None
        ]
        job_titles = self._job_title_names(colleagues, correlation_id)
        photos = self._photo_urls(colleagues, access_token, correlation_id)

        total_items = result.total_items - 1 if removed_self else result.total_items
        return AssigneeOptionPageView(
            items=tuple(
                AssigneeOptionView(
                    id=entry.id,
                    name=entry.name or "",
                    job_title_name=job_titles.get(entry.job_title_id or ""),
                    photo_url=photos.get(entry.photo_file_id or ""),
                )
                for entry in colleagues
            ),
            page=result.page,
            page_size=result.page_size,
            total_items=total_items,
            total_pages=result.total_pages,
        )

    def _job_title_names(
        self, entries: Sequence[DirectoryEntry], correlation_id: str | None
    ) -> dict[str, str]:
        ids = [entry.job_title_id for entry in entries if entry.job_title_id]
        if not ids:
            return {}
        try:
            refs = self._job_titles.lookup(list(dict.fromkeys(ids)), correlation_id)
        except DependencyUnavailableError:
            # Sem Estrutura Organizacional, os itens saem sem `jobTitleName`.
            return {}
        return {ref.id: ref.name for ref in refs}

    def _photo_urls(
        self,
        entries: Sequence[DirectoryEntry],
        access_token: str | None,
        correlation_id: str | None,
    ) -> dict[str, str]:
        file_ids = sorted({entry.photo_file_id for entry in entries if entry.photo_file_id})
        if not file_ids:
            return {}
        with ThreadPoolExecutor(max_workers=min(PHOTO_URL_WORKERS, len(file_ids))) as pool:
            pending = {
                file_id: pool.submit(
                    self._photos.issue_read_url, file_id, access_token, correlation_id
                )
                for file_id in file_ids
            }
        urls: dict[str, str] = {}
        for file_id, future in pending.items():
            try:
                url = future.result()
            except DependencyUnavailableError:
                # Sem Arquivos, a foto sai sem URL; o circuit breaker apressa as demais.
                continue
            if url is not None:
                urls[file_id] = url
        return urls
