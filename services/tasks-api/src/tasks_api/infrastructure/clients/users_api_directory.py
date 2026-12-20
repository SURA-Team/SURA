"""Diretorio de colaboradores do Servico de Usuarios (contrato de Usuarios; SPEC-035, T055).

`lookupUserDirectory` (`GET /users/directory/lookup`) e `listUserDirectory`
(`GET /users/directory`) sao operacoes internas sem credencial de usuario: o chamador e o
tasks-api, com o token de servico para `usuarios` (ADR-031), que `InternalHttpCaller`
envia. As respostas trazem so `id`, `name`, `status`, `photoFileId`, `propertyId`,
`sectorId` e `jobTitleId`. Copiado do chat-api e adaptado: `list_by_property` filtra pela
propriedade (`propertyId`, D5) e o item traz o setor (D10).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.user_directory import (
    LOOKUP_MAX_IDS,
    DirectoryEntry,
    DirectoryPage,
)
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller

LIST_PATH = "users/directory"
LOOKUP_PATH = "users/directory/lookup"
# Pagina maxima de `listUserDirectory` e o limite de `sectorId` por chamada (SPEC-038, D3).
TEAM_PAGE_SIZE = 100
MAX_SECTOR_IDS = 50


class UsersApiDirectoryClient:
    """Implementa a porta `UserDirectory` sobre o Servico de Usuarios."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def list_by_property(
        self,
        property_id: str,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> DirectoryPage:
        params: list[tuple[str, str | int]] = [
            ("propertyId", property_id),
            ("page", page),
            ("pageSize", page_size),
        ]
        if search is not None:
            params.append(("search", search))
        response = self._caller.get(LIST_PATH, params=params, correlation_id=correlation_id)

        try:
            data = response.json()["data"]
            pagination = data["pagination"]
            items = data["items"]
            if not isinstance(items, list):
                raise TypeError("items deve ser uma lista.")
            result = DirectoryPage(
                items=tuple(_parse_entry(item) for item in items),
                page=_int(pagination["page"]),
                page_size=_int(pagination["pageSize"]),
                total_items=_int(pagination["totalItems"]),
                total_pages=_int(pagination["totalPages"]),
            )
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc

        self._caller.record_success()
        return result

    def list_in_sectors(
        self,
        property_id: str,
        sector_ids: Sequence[str],
        correlation_id: str | None,
    ) -> list[DirectoryEntry]:
        """Os ativos dos setores da propriedade, todas as paginas (SPEC-038, D3).

        Mais de 50 setores viram varias chamadas, como o limite de `sectorId` do contrato.
        """

        unique_ids = list(dict.fromkeys(sector_ids))
        entries: list[DirectoryEntry] = []
        for start in range(0, len(unique_ids), MAX_SECTOR_IDS):
            chunk = unique_ids[start : start + MAX_SECTOR_IDS]
            page = 1
            while True:
                params: list[tuple[str, str | int]] = [
                    ("propertyId", property_id),
                    *(("sectorId", sector_id) for sector_id in chunk),
                    ("page", page),
                    ("pageSize", TEAM_PAGE_SIZE),
                ]
                response = self._caller.get(
                    LIST_PATH, params=params, correlation_id=correlation_id
                )
                try:
                    data = response.json()["data"]
                    items = data["items"]
                    if not isinstance(items, list):
                        raise TypeError("items deve ser uma lista.")
                    entries.extend(_parse_entry(item) for item in items)
                    total_pages = _int(data["pagination"]["totalPages"])
                except (ValueError, KeyError, TypeError) as exc:
                    self._caller.record_invalid_response(correlation_id, exc)
                    raise DependencyUnavailableError(self._caller.dependency) from exc
                self._caller.record_success()
                if page >= total_pages:
                    break
                page += 1

        return entries

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        """Colaboradores em qualquer situacao; o identificador sem usuario fica de fora.

        Mais de 100 identificadores viram varias chamadas, na ordem recebida.
        """

        unique_ids = list(dict.fromkeys(ids))
        entries: list[DirectoryEntry] = []
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                LOOKUP_PATH,
                params=[("id", user_id) for user_id in chunk],
                correlation_id=correlation_id,
            )
            try:
                items = response.json()["data"]["items"]
                if not isinstance(items, list):
                    raise TypeError("items deve ser uma lista.")
                entries.extend(_parse_entry(item) for item in items)
            except (ValueError, KeyError, TypeError) as exc:
                self._caller.record_invalid_response(correlation_id, exc)
                raise DependencyUnavailableError(self._caller.dependency) from exc
            self._caller.record_success()

        return entries


def _parse_entry(item: Any) -> DirectoryEntry:
    if not isinstance(item, dict):
        raise TypeError("Item do diretorio em formato invalido.")
    return DirectoryEntry(
        id=_str(item["id"]),
        status=_str(item["status"]),
        name=_optional_str(item.get("name")),
        photo_file_id=_optional_str(item.get("photoFileId")),
        property_id=_optional_str(item.get("propertyId")),
        sector_id=_optional_str(item.get("sectorId")),
        job_title_id=_optional_str(item.get("jobTitleId")),
    )


def _str(value: Any) -> str:
    if not isinstance(value, str):
        raise TypeError("Campo de texto em formato invalido.")
    return value


def _optional_str(value: Any) -> str | None:
    return None if value is None else _str(value)


def _int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Campo inteiro em formato invalido.")
    return value
