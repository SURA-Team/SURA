"""Nome e foto das pessoas da tarefa, na lista e no detalhe (SPEC-036, T020; D10 e D17).

Uma chamada a `lookupUserDirectory`, que devolve tambem quem ja foi inativado. A foto so e
emitida quando quem chama pede: o detalhe pede, e a lista nao, porque o item nao a mostra.
Nada aqui derruba a leitura da tarefa (ADR-015): sem Usuarios, nenhuma pessoa volta; sem
Arquivos, a pessoa volta sem a foto.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.photo_url_batch import issue_photo_urls
from tasks_api.application.ports.photo_urls import PhotoUrls
from tasks_api.application.ports.user_directory import UserDirectory


@dataclass(frozen=True, slots=True)
class TaskPersonView:
    id: str
    name: str
    photo_url: str | None = None


class TaskPeople:
    def __init__(self, users: UserDirectory, photos: PhotoUrls) -> None:
        self._users = users
        self._photos = photos

    def __call__(
        self,
        person_ids: Iterable[str],
        *,
        with_photos: bool,
        access_token: str | None,
        correlation_id: str | None,
    ) -> dict[str, TaskPersonView]:
        """As pessoas encontradas, por identificador; quem nao volta fica de fora.

        Quem ainda nao tem nome (autocadastro nao concluido) tambem fica de fora, porque
        `TaskPerson.name` e obrigatorio no contrato.
        """

        ids = list(dict.fromkeys(person_ids))
        if not ids:
            return {}
        try:
            entries = self._users.lookup(ids, correlation_id)
        except DependencyUnavailableError:
            return {}

        photo_urls: dict[str, str] = {}
        if with_photos:
            photo_urls = issue_photo_urls(
                self._photos,
                [entry.photo_file_id for entry in entries if entry.name and entry.photo_file_id],
                access_token,
                correlation_id,
            )
        return {
            entry.id: TaskPersonView(
                id=entry.id,
                name=entry.name,
                photo_url=photo_urls.get(entry.photo_file_id or ""),
            )
            for entry in entries
            if entry.name
        }
